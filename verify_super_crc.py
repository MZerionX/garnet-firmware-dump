#!/usr/bin/env python3
"""Port of Xiaomi flash_gen_crc_list.py gen_sparse_crc (py2) to verify super.img
against images/sparsecrclist.txt: 'super 10 0x... ...'"""
import sys, struct, copy, binascii

MAX_DOWNLOAD_SIZE = 768*1024*1024
SPARSE_IMAGE_HEAD_SZ = 28
SPARSE_CHUNK_HEAD_SZ = 12
SPARSE_OVER_HEAD_SZ = SPARSE_IMAGE_HEAD_SZ + 2*SPARSE_CHUNK_HEAD_SZ + 4

class SparseChunk:
    __slots__ = ('type','size','total_sz','data_sz','bksz','data')
    def __init__(self):
        self.type=0; self.size=0; self.total_sz=0; self.data_sz=0; self.bksz=0; self.data=b''

def split_sparse_chunk(backed_sz, bck, sck):
    split_max_len = MAX_DOWNLOAD_SIZE - SPARSE_OVER_HEAD_SZ
    backed_real_sz = backed_sz[0] - SPARSE_CHUNK_HEAD_SZ - 4
    if backed_real_sz + bck.data_sz <= split_max_len:
        backed_sz[0] += bck.total_sz
        return 0, 0
    elif backed_real_sz >= (split_max_len*7)//8:
        if bck.total_sz <= split_max_len:
            backed_sz[0] = bck.total_sz + SPARSE_IMAGE_HEAD_SZ + SPARSE_CHUNK_HEAD_SZ
            return 0, 1
        else:
            over_flag = 1
            backed_real_sz = 0
    else:
        over_flag = 0
    split_sz = bck.bksz * ((split_max_len - backed_real_sz) // bck.bksz)
    sck.type = bck.type
    sck.size = bck.size
    sck.bksz = bck.bksz
    sck.data_sz = bck.data_sz - split_sz
    sck.total_sz = sck.data_sz + SPARSE_CHUNK_HEAD_SZ
    sck.data = bck.data[split_sz:]
    sck.size = sck.total_sz // sck.bksz
    bck.data_sz = split_sz
    bck.total_sz = bck.data_sz + SPARSE_CHUNK_HEAD_SZ
    bck.data = bck.data[:bck.data_sz]
    bck.size = bck.total_sz // bck.bksz
    if over_flag == 1:
        backed_sz[0] = bck.total_sz
        return 1, 1
    else:
        backed_sz[0] = SPARSE_CHUNK_HEAD_SZ + SPARSE_IMAGE_HEAD_SZ
        return 1, 2

def read_chunk(FH, blk_sz):
    c = SparseChunk()
    header = struct.unpack("<2H2I", FH.read(12))
    c.type, _res, c.size, c.total_sz = header
    c.bksz = blk_sz
    c.data_sz = c.total_sz - SPARSE_CHUNK_HEAD_SZ
    if c.type == 0xCAC1:
        if c.data_sz != c.size * blk_sz:
            raise Exception("raw size mismatch")
        c.data = FH.read(c.data_sz)
    elif c.type == 0xCAC2:
        if c.data_sz != 4:
            raise Exception("fill size mismatch")
        c.data = FH.read(4)
    elif c.type == 0xCAC3:
        if c.data_sz != 0:
            print("DONT_CARE non-zero data_sz")
    elif c.type == 0xCAC4:
        if c.data_sz != 4:
            raise Exception("crc chunk size mismatch")
        c.data = FH.read(4)
    else:
        raise Exception("Unknown chunk type 0x%04X" % c.type)
    return c

def calc_crc(chunk, crc):
    if chunk.type == 0xCAC1:
        crc = binascii.crc32(chunk.data, crc)
    elif chunk.type == 0xCAC2:
        fill_buf = chunk.data * (chunk.bksz // chunk.data_sz)
        for _ in range(1, chunk.size + 1):
            crc = binascii.crc32(fill_buf, crc)
    return crc

def gen_sparse_crc(path):
    sparse_parts = 0
    crc_list = [0] * 20
    backedsize = [SPARSE_IMAGE_HEAD_SZ]
    with open(path, 'rb') as FH:
        header = struct.unpack("<I4H4I", FH.read(28))
        magic, maj, mn, fhs, chs, blk, tot_blks, tot_ch, cks = header
        assert magic == 0xED26FF3A and maj == 1 and mn == 0
        assert fhs == 28 and chs == 12
        print("%s: %d blocks of %d in %d chunks" % (path, tot_blks, blk, tot_ch))
        for _ in range(tot_ch):
            rchunk = read_chunk(FH, blk)
            split_flag = 1
            sck = SparseChunk()
            while split_flag == 1:
                split_flag, part = split_sparse_chunk(backedsize, rchunk, sck)
                if part == 1:
                    sparse_parts += 1
                crc_list[sparse_parts] = calc_crc(rchunk, crc_list[sparse_parts])
                if part == 2:
                    sparse_parts += 1
                rchunk = copy.deepcopy(sck)
    return sparse_parts + 1, crc_list

if __name__ == '__main__':
    img, crclist = sys.argv[1], sys.argv[2]
    expected = None
    with open(crclist) as f:
        for line in f:
            parts = line.split()
            if parts and parts[0] == 'super':
                expected = [int(x, 16) for x in parts[2:]]
                count = int(parts[1])
    n, crcs = gen_sparse_crc(img)
    got = [c & 0xFFFFFFFF for c in crcs[:n]]
    exp = [c & 0xFFFFFFFF for c in expected]
    print("count: got=%d expected=%d" % (n, count if expected else -1))
    ok = (n == count) and got == exp
    for i, (g) in enumerate(got):
        e = exp[i] if i < len(exp) else None
        print("  part %d: got 0x%08x exp %s %s" % (i, g, ('0x%08x' % e) if e is not None else '-', 'OK' if g == e else 'MISMATCH'))
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
