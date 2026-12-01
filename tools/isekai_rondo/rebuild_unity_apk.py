#!/usr/bin/env python3
"""Rebuild the Isekai Rondo v1.1.8g UnityFS TextAssets from a translation CSV.

Supported input: the supplied v1.1.8g APK, UnityFS v8 / Unity 6000.2.6f2,
resources.assets SerializedFile v22. Output is an unsigned APK. The script
updates TextAsset sizes, SerializedFile object byte offsets and UnityFS node/
block sizes. It does not patch undocumented message-interpreter branch logic;
perform in-game verification before public distribution.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, re, struct, zipfile
from pathlib import Path
import lz4.block

BUNDLE = "assets/bin/Data/data.unity3d"
TARGET_NODE = "resources.assets"

def align(x: int, n: int) -> int:
    return (x + n - 1) // n * n

def read_cstr(buf: bytes, pos: int) -> tuple[str, int]:
    end = buf.index(b"\0", pos)
    return buf[pos:end].decode("utf-8"), end + 1

def parse_bundle(raw: bytes) -> dict:
    p = 8
    if raw[:8] != b"UnityFS\0":
        raise ValueError("APK data is not a UnityFS bundle")
    version = struct.unpack_from(">I", raw, p)[0]; p += 4
    player, p = read_cstr(raw, p)
    engine, p = read_cstr(raw, p)
    declared, csize, usize, flags = struct.unpack_from(">QIII", raw, p)
    if declared != len(raw):
        raise ValueError("UnityFS bundle-size field mismatch")
    if version != 8 or engine != "6000.2.6f2":
        raise ValueError("This rewriter only supports UnityFS v8 / Unity 6000.2.6f2")
    ip = align(p + 20, 16)
    packed_info = raw[ip:ip+csize]
    codec = flags & 0x3f
    if codec == 0:
        info = packed_info
    elif codec in (2, 3):
        info = lz4.block.decompress(packed_info, uncompressed_size=usize)
    else:
        raise ValueError("Unsupported block-table compression codec")
    if len(info) != usize:
        raise ValueError("UnityFS block-table size mismatch")
    h = info[:16]
    count = struct.unpack_from(">I", info, 16)[0]
    q, blocks = 20, []
    for _ in range(count):
        u, c, f = struct.unpack_from(">IIH", info, q); q += 10
        blocks.append((u, c, f))
    node_count = struct.unpack_from(">I", info, q)[0]; q += 4
    nodes = []
    for _ in range(node_count):
        off, size, nf = struct.unpack_from(">QQI", info, q); q += 20
        name, q = read_cstr(info, q)
        nodes.append({"offset": off, "size": size, "flags": nf, "name": name})
    dp = ip + csize
    if flags & 0x200:
        dp = align(dp, 16)
    data = bytearray()
    for u, c, f in blocks:
        chunk = raw[dp:dp+c]; dp += c
        method = f & 0x3f
        if method == 0:
            dec = chunk
        elif method in (2, 3):
            dec = lz4.block.decompress(chunk, uncompressed_size=u)
        else:
            raise ValueError("Unsupported UnityFS data-block codec")
        if len(dec) != u:
            raise ValueError("UnityFS data-block decompression mismatch")
        data.extend(dec)
    return {"version": version, "player": player, "engine": engine,
            "flags": flags, "hash": h, "blocks": blocks, "nodes": nodes,
            "data": bytes(data)}

def pack_bundle(b: dict, data: bytes, nodes: list[dict]) -> bytes:
    chunk_size = max(x[0] for x in b["blocks"])
    default_flag = next((f for _, _, f in b["blocks"] if (f & 0x3f) in (2,3)), 3)
    packed_blocks, new_blocks = [], []
    for i in range(0, len(data), chunk_size):
        chunk = data[i:i+chunk_size]
        old_idx = min(i // chunk_size, len(b["blocks"])-1)
        flag = b["blocks"][old_idx][2]
        method = flag & 0x3f
        if method not in (0,2,3):
            flag, method = default_flag, default_flag & 0x3f
        packed = chunk if method == 0 else lz4.block.compress(
            chunk, mode="high_compression" if method == 3 else "default", store_size=False)
        packed_blocks.append(packed)
        new_blocks.append((len(chunk), len(packed), flag))
    table = bytearray(b"\0" * 16)
    table += struct.pack(">I", len(new_blocks))
    for u, c, f in new_blocks:
        table += struct.pack(">IIH", u, c, f)
    table += struct.pack(">I", len(nodes))
    for n in nodes:
        table += struct.pack(">QQI", n["offset"], n["size"], n["flags"])
        table += n["name"].encode("utf-8") + b"\0"
    method = b["flags"] & 0x3f
    if method == 0:
        packed_table = bytes(table)
    elif method in (2,3):
        packed_table = lz4.block.compress(bytes(table),
            mode="high_compression" if method == 3 else "default", store_size=False)
    else:
        raise ValueError("Unsupported UnityFS table compression codec")
    head = bytearray(b"UnityFS\0" + struct.pack(">I", b["version"]) +
                     b["player"].encode() + b"\0" + b["engine"].encode() + b"\0")
    size_pos = len(head)
    head += struct.pack(">QIII", 0, len(packed_table), len(table), b["flags"])
    head += b"\0" * (align(len(head), 16)-len(head))
    out = head + packed_table
    if b["flags"] & 0x200:
        out += b"\0" * (align(len(out),16)-len(out))
    for block in packed_blocks:
        out += block
    struct.pack_into(">Q", out, size_pos, len(out))
    return bytes(out)

def parse_resources(sf: bytes) -> dict:
    version = struct.unpack_from(">I", sf, 8)[0]
    if version != 22:
        raise ValueError("Unsupported resources.assets SerializedFile version")
    meta = struct.unpack_from(">I", sf, 20)[0]
    fsize = struct.unpack_from(">Q", sf, 24)[0]
    data_off = struct.unpack_from(">Q", sf, 32)[0]
    if fsize != len(sf) or meta > data_off or data_off > len(sf):
        raise ValueError("Invalid resources.assets header")
    # Verified layout for this exact game build: 89,685 24-byte object records.
    rec_start, count = 4688, 89685
    if rec_start + count*24 > data_off:
        raise ValueError("Object table exceeds SerializedFile metadata")
    records = []
    for i in range(count):
        rp = rec_start + i*24
        pid, start, size, typ = struct.unpack_from("<qqIi", sf, rp)
        records.append({"pid":pid,"start":start,"size":size,"type":typ,"rp":rp})
    if records[0]["pid"] != 1 or records[-1]["pid"] != count:
        raise ValueError("Unexpected SerializedFile pathID sequence")
    data = sf[data_off:]
    if any(r["start"]+r["size"] > len(data) for r in records):
        raise ValueError("Object table record points outside file")
    return {"data_off":data_off,"records":records,"data":data}

def get_textasset(info: dict, pid: int, expected: str):
    r = info["records"][pid-1]
    if r["pid"] != pid or r["type"] != 4:
        raise ValueError("TextAsset pathID/type mismatch for " + expected)
    obj = info["data"][r["start"]:r["start"]+r["size"]]
    nl = struct.unpack_from("<i", obj, 0)[0]
    if nl < 0 or nl > len(obj)-8:
        raise ValueError("Invalid TextAsset name length")
    name = obj[4:4+nl].decode("utf-8")
    if name != expected:
        raise ValueError("Expected TextAsset %s, got %s" % (expected, name))
    lp = 4 + nl + (-nl % 4)
    sl = struct.unpack_from("<I", obj, lp)[0]
    ss, se = lp+4, lp+4+sl
    if se > len(obj) or len(obj) != align(se, 4) or any(obj[se:]):
        raise ValueError("TextAsset tail padding / script length mismatch: " + name)
    return r, obj, ss, sl

TOKEN = re.compile(r"%[^%\r\n]*%|\\[A-Za-z]")

def load_rows(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"id","asset","path_id","original","translation"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError("Translation CSV missing columns: " + ", ".join(sorted(missing)))
        return [{k:(v or "") for k,v in row.items() if k is not None} for row in reader]

def apply_translations(sf: bytes, rows: list[dict], allow_partial: bool):
    info = parse_resources(sf)
    groups, ids, missing = {}, set(), []
    for r in rows:
        ident = (r.get("id") or "").strip()
        if not ident or ident in ids:
            raise ValueError("Empty or duplicate text ID: " + repr(ident))
        ids.add(ident)
        tr = r.get("translation","")
        if not tr.strip():
            missing.append(ident); continue
        if TOKEN.findall(r["original"]) != TOKEN.findall(tr):
            raise ValueError("Control-code mismatch: " + ident)
        groups.setdefault(r["asset"], []).append(r)
    if missing and not allow_partial:
        raise ValueError("Final build blocked: %d/%d translations are blank; first IDs: %s" %
                         (len(missing), len(rows), ", ".join(missing[:8])))
    if not groups:
        raise ValueError("No translated strings found")
    changes = {}
    for asset, rs in groups.items():
        pids = {int(r["path_id"]) for r in rs}
        if len(pids) != 1:
            raise ValueError("Inconsistent pathID for " + asset)
        pid = pids.pop()
        _, obj, ss, sl = get_textasset(info, pid, asset)
        script = obj[ss:ss+sl]
        out, cursor = bytearray(), 0
        for r in sorted(rs, key=lambda x:int(x["id"].rsplit(":",1)[1])):
            off = int(r["id"].rsplit(":",1)[1])
            src, dst = r["original"].encode(), r["translation"].encode()
            end = off + len(src)
            if off < cursor or script[off:end] != src:
                raise ValueError("Source bytes mismatch/overlap: " + r["id"])
            if end >= len(script) or script[end] != 0:
                raise ValueError("Text NUL terminator missing: " + r["id"])
            out += script[cursor:off] + dst + b"\0"
            cursor = end + 1
        out += script[cursor:]
        new_obj = bytearray(obj[:ss-4]) + struct.pack("<I", len(out)) + out
        new_obj += b"\0" * (align(len(new_obj),4)-len(new_obj))
        if bytes(new_obj) != obj:
            changes[pid] = bytes(new_obj)
    if not changes:
        raise ValueError("No changes to apply")
    old = info["data"]
    new, cursor = bytearray(), 0
    meta = bytearray(sf[:info["data_off"]])
    for r in info["records"]:
        start, size = r["start"], r["size"]
        if start < cursor:
            raise ValueError("Overlapping object records")
        new += old[cursor:start]
        new += b"\0" * (align(len(new),8)-len(new))
        new_start = len(new)
        obj = old[start:start+size]
        obj = changes.get(r["pid"], obj)
        new += obj
        struct.pack_into("<qI", meta, r["rp"]+8, new_start, len(obj))
        cursor = start+size
    new += old[cursor:]
    sf2 = bytearray(meta + new)
    struct.pack_into(">Q", sf2, 24, len(sf2))
    return bytes(sf2), {"changed_textassets":len(changes),
                        "translated_rows":sum(len(v) for v in groups.values()),
                        "blank_rows":len(missing),
                        "resources_assets_delta":len(sf2)-len(sf)}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apk", type=Path, required=True)
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--allow-partial", action="store_true")
    args = ap.parse_args()
    rows = load_rows(args.csv)
    with zipfile.ZipFile(args.apk) as zin:
        if zin.testzip():
            raise ValueError("Input APK ZIP CRC test failed")
        raw = zin.read(BUNDLE)
        bundle = parse_bundle(raw)
        node = next((n for n in bundle["nodes"] if n["name"] == TARGET_NODE), None)
        if node is None:
            raise ValueError("resources.assets node is missing")
        start, end = node["offset"], node["offset"]+node["size"]
        old_sf = bundle["data"][start:end]
        new_sf, stats = apply_translations(old_sf, rows, args.allow_partial)
        delta = len(new_sf)-len(old_sf)
        nodes = [dict(n) for n in bundle["nodes"]]
        for n in nodes:
            if n["name"] == TARGET_NODE:
                n["size"] = len(new_sf)
            elif n["offset"] >= end:
                n["offset"] += delta
        new_data = bundle["data"][:start] + new_sf + bundle["data"][end:]
        new_bundle = pack_bundle(bundle, new_data, nodes)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.output, "w") as zout:
            for zinfo in zin.infolist():
                upper = zinfo.filename.upper()
                if zinfo.filename == BUNDLE:
                    zout.writestr(zinfo, new_bundle)
                elif upper.startswith("META-INF/") and upper.endswith((".SF",".RSA",".DSA",".EC","MANIFEST.MF")):
                    continue
                else:
                    zout.writestr(zinfo, zin.read(zinfo.filename))
    with zipfile.ZipFile(args.output) as z:
        if z.testzip():
            raise ValueError("Rebuilt APK ZIP CRC test failed")
        b2 = parse_bundle(z.read(BUNDLE))
        n2 = next(n for n in b2["nodes"] if n["name"] == TARGET_NODE)
        sf2 = b2["data"][n2["offset"]:n2["offset"]+n2["size"]]
        if struct.unpack_from(">Q", sf2, 24)[0] != len(sf2):
            raise ValueError("Rebuilt SerializedFile size header mismatch")
    report = {"input_sha256":hashlib.sha256(args.apk.read_bytes()).hexdigest(),
              "output_sha256":hashlib.sha256(args.output.read_bytes()).hexdigest(),
              "unityfs_blocks":len(b2["blocks"]), "unityfs_nodes":len(b2["nodes"]),
              "apk_zip_test":"passed", "unsigned_output":True,
              "runtime_script_jump_audit":"not proven; device testing required", **stats}
    args.output.with_suffix(args.output.suffix+".report.json").write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
