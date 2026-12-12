#!/usr/bin/env python3
"""Standalone extractor for Android sparse + dynamic partitions (super.img).

Reproduces simg2img + lpdump/lpunpack behaviour without liblp/android-tools:
 reads a sparse image, parses LP metadata, and streams out EXT4 images
 for the requested logical partitions (no full-size intermediate file).
"""
import struct, sys, os, hashlib, json

CHUNK_RAW, CHUNK_FILL, CHUNK_DONT_CARE, CHUNK_CRC32 = 0xCAC1, 0xCAC2, 0xCAC3, 0xCAC4
SPARSE_MAGIC = 0xED26FF3A
GEOM_MAGIC = 0x616C4467
META_MAGIC = 0x414C5030


class Sparse:
    """Random-access reader over an Android sparse image (raw-offset view)."""

    def __init__(self, path):
        self.f = open(path, 'rb')
        hdr = self.f.read(28)
        magic, maj, mnr, fhs, chs, self.blk, self.total_blks, self.total_chunks, cs = \
            struct.unpack('<IHHHHIIII', hdr)
        assert magic == SPARSE_MAGIC, "not a sparse image"
        assert (fhs, chs) == (28, 12), "unexpected sparse header size"
        self.size = self.total_blks * self.blk
        self.raw = []          # (raw_start, length, file_offset)
        off = fhs
        raw_pos = 0
        self.f.seek(off)
        # NOTE: this vendor's sparse writer stores fields as
        # (type, reserved, total_blocks, chunk_bytes) -- detect that layout.
        self.f.seek(off)
        probe = self.f.read(12)
        t, r, f3, f4 = struct.unpack('<HHII', probe)
        swapped = (f4 >= 12 and (f4 == 12 + f3 * self.blk or f4 in (12, 16)))
        self.f.seek(off)
        for _ in range(self.total_chunks):
            ch = self.f.read(chs)
            a, _res, b3, b4 = struct.unpack('<HHII', ch[:12])
            if swapped:
                ctype, tsize, chunk_bytes = a, b3, b4
            else:
                ctype, chunk_bytes, tsize = a, b3, b4
            data_off = self.f.tell()
            nbytes = tsize * self.blk
            if ctype == CHUNK_RAW:
                self.raw.append((raw_pos, nbytes, data_off, None))
            elif ctype == CHUNK_FILL:
                self.f.seek(data_off)
                fill = self.f.read(4)
                self.raw.append((raw_pos, nbytes, None, fill))
            elif ctype == CHUNK_DONT_CARE:
                self.raw.append((raw_pos, nbytes, None, None))
            elif ctype == CHUNK_CRC32:
                pass
            else:
                raise RuntimeError("unknown chunk type %#x at %d" % (ctype, self.f.tell() - chs))
            self.f.seek(data_off + chunk_bytes - chs)
            raw_pos += nbytes
        assert raw_pos == self.size, "sparse expansion size mismatch"

    def read(self, offset, length):
        out = bytearray(length)
        end = offset + length
        pos = 0
        for r0, ln, fo, fill in self.raw:
            r1 = r0 + ln
            if r1 <= offset or r0 >= end:
                continue
            s, e = max(r0, offset), min(r1, end)
            n = e - s
            if fo is not None:
                self.f.seek(fo + (s - r0))
                out[pos:pos + n] = self.f.read(n)
            elif fill is not None:
                pat = fill * (n // 4 + 1)
                out[pos:pos + n] = pat[:n]
            # else: zeros, already in out
            pos += n
        return bytes(out)

    def stream_to(self, offset, length, outfile, bufsize=8 << 20):
        """Copy a raw range to outfile efficiently using the extent map."""
        end = offset + length
        for r0, ln, fo, fill in self.raw:
            r1 = r0 + ln
            if r1 <= offset or r0 >= end:
                continue
            s, e = max(r0, offset), min(r1, end)
            left = e - s
            if fo is not None:
                self.f.seek(fo + (s - r0))
                while left:
                    b = self.f.read(min(bufsize, left))
                    if not b:
                        raise IOError("short read")
                    outfile.write(b)
                    left -= len(b)
            elif fill is not None:
                pat = (fill * (bufsize // 4 + 1))[:bufsize]
                while left:
                    n = min(bufsize, left)
                    outfile.write(pat[:n])
                    left -= n
            else:
                while left:
                    n = min(bufsize, left)
                    outfile.write(b'\0' * n)
                    left -= n
        written = outfile.tell()
        if written != length:
            raise IOError("size mismatch: %d != %d" % (written, length))


def parse_metadata(img):
    # Layout (liblp): [reserved 4096][geometry @4096][backup geometry @8192][metadata slots @12288...]
    g = None
    geo_off = 0
    for cand_off in (4096, 0):
        cand = img.read(cand_off, 52)
        if struct.unpack('<I', cand[:4])[0] == GEOM_MAGIC:
            g, geo_off = cand, cand_off
            break
    assert g is not None, "geometry not found"
    magic, ssize, checksum, meta_max, slots, lbs = struct.unpack('<II32sIII', g)

    meta_off = None
    hdr = None
    for cand_off in (geo_off + 8192, 12288, 4096, geo_off + 4096):
        h = img.read(cand_off, 80)
        if struct.unpack('<I', h[:4])[0] == META_MAGIC:
            meta_off, hdr = cand_off, h
            break
    assert hdr is not None, "metadata header not found"
    (mmagic, major, minor, hsize, hcsum, tables_size, tcsum) = \
        struct.unpack('<IHHI32sI32s', hdr[:80])
    # 4 table descriptors (partitions, extents, groups, block devices) follow at +80
    desc_blob = img.read(meta_off + 80, 48)
    p_off, p_num, p_size = struct.unpack('<III', desc_blob[0:12])
    x_off, x_num, x_size = struct.unpack('<III', desc_blob[12:24])
    g_off, g_num, g_size = struct.unpack('<III', desc_blob[24:36])
    b_off, b_num, b_size = struct.unpack('<III', desc_blob[36:48])
    tables_start = meta_off + hsize

    parts = []
    for i in range(p_num):
        d = img.read(tables_start + p_off + i * p_size, p_size)
        name = d[:36].split(b'\0')[0].decode()
        attrib, first_x, num_x, grp = struct.unpack('<IIII', d[36:52])
        parts.append(dict(name=name, attributes=attrib, first_extent=first_x,
                          num_extents=num_x, group=grp))

    exts = []
    for i in range(x_num):
        d = img.read(tables_start + x_off + i * x_size, x_size)
        num_sectors, target_type, target_data, target_source = \
            struct.unpack('<QIQI', d[:24])
        exts.append(dict(sectors=num_sectors, type=target_type,
                         data=target_data, source=target_source))

    groups = []
    for i in range(g_num):
        d = img.read(tables_start + g_off + i * g_size, g_size)
        groups.append(dict(name=d[:36].split(b'\0')[0].decode(),
                           flags=struct.unpack('<I', d[40:44])[0]))

    devs = []
    for i in range(b_num):
        d = img.read(tables_start + b_off + i * b_size, b_size)
        devs.append(dict(first_sector=struct.unpack('<Q', d[:8])[0],
                         num_sectors=struct.unpack('<Q', d[8:16])[0],
                         name=d[24:24 + struct.unpack('<I', d[20:24])[0]].decode(errors='replace')))

    info = dict(geometry=dict(metadata_max_size=meta_max, slots=slots,
                              logical_block_size=lbs),
                header=dict(major=major, minor=minor, tables_size=tables_size),
                partitions=parts, extents=exts, groups=groups, block_devices=devs)
    return info


def main():
    super_path = sys.argv[1]
    outdir = sys.argv[2]
    want = sys.argv[3:]
    os.makedirs(outdir, exist_ok=True)
    img = Sparse(super_path)
    print("sparse: %s  logical_size=%.2f GiB  block=%d  raw_ranges=%d"
          % (super_path, img.size / 2**30, img.blk, len(img.raw)))
    info = parse_metadata(img)
    with open(os.path.join(outdir, 'super_metadata.json'), 'w') as fh:
        json.dump(info, fh, indent=2)

    print("\n%-24s %-12s %-14s %s" % ("PARTITION", "GROUP", "SIZE", "EXTENTS"))
    for p in info['partitions']:
        px = info['extents'][p['first_extent']:p['first_extent'] + p['num_extents']]
        size = sum(e['sectors'] for e in px) * 512
        grp = info['groups'][p['group']]['name'] if p['group'] < len(info['groups']) else '?'
        print("%-24s %-12s %-14s %d" % (p['name'], grp, "%.1f MiB" % (size / 2**20), p['num_extents']))

    if not want:
        return
    byname = {p['name']: p for p in info['partitions']}
    for name in want:
        matches = [p for p in info['partitions'] if p['name'] == name or p['name'].rsplit('_', 1)[0] == name]
        if not matches:
            print("!! not found: %s" % name)
            continue
        for p in matches:
            px = info['extents'][p['first_extent']:p['first_extent'] + p['num_extents']]
            total = sum(e['sectors'] for e in px) * 512
            out = os.path.join(outdir, p['name'] + '.img')
            print("\n-> %s  (%.2f MiB, %d extents)" % (p['name'], total / 2**20, len(px)))
            with open(out, 'wb') as fh:
                for e in px:
                    if e['type'] == 0:  # LINEAR
                        img.stream_to(e['data'] * 512, e['sectors'] * 512, fh)
                    elif e['type'] == 1:  # ZERO
                        fh.truncate(fh.tell() + e['sectors'] * 512)
            print("   %s" % out)


if __name__ == '__main__':
    main()
