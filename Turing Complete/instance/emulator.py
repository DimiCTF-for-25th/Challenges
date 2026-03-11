import struct

def u64(x): return x & 0xFFFFFFFFFFFFFFFF
def hidword(x): return (x >> 32) & 0xFFFFFFFF
def lodword(x): return x & 0xFFFFFFFF

def delta(b):
    if b[1] == 0x81:
        imm32 = int.from_bytes(b[3:7], "little", signed=False)
        if b[2] == 0xC3: return imm32
        elif b[2] == 0xEB: return -imm32
    elif b[1] == 0x83:
        imm8 = int.from_bytes(b[3:4], "little", signed=True)
        if b[2] == 0xC3: return imm8
        elif b[2] == 0xEB: return -imm8

class Mem:
    def __init__(self, bin, param):
        self.status = 1
        self.res = 0
        self.buffer = bytearray(0x2000) + bytearray(open(bin,'rb').read())

        self.w64(0x0b0, 0x180)
        self.w64(0x0b8, 0x1)
        self.w64(0x0dc, 0xa)
        self.w64(0x0f8, 0x0c8)
        self.w64(0x100, 0x1)
        self.w64(0x178, 0x2)
        self.write(0x180, param)

    def read(self, addr, n):
        if addr == 0xDEADBEEF: return self.status.to_bytes(8,'little')
        elif addr == 0x404040: return self.res.to_bytes(8,'little')
        return bytes(self.buffer[addr:addr+n])
        
    def write(self, addr, data):
        if addr == 0xDEADBEEF: self.status = int.from_bytes(data,'little')
        elif addr == 0x404040: self.res = int.from_bytes(data,'little')
        else: self.buffer[addr:addr+len(data)] = data

    def u8(self, a):  return self.read(a,1)[0]
    def u16(self,a):  return struct.unpack_from("<H", self.read(a,2))[0]
    def u32(self,a):  return struct.unpack_from("<I", self.read(a,4))[0]
    def u64(self,a):  return struct.unpack_from("<Q", self.read(a,8))[0]
    def w64(self,a,v): self.write(a, struct.pack("<Q", u64(v)))

def play(mem):
    p = 0x2180
    while p < len(mem.buffer):
        addr = mem.u64(p + 0)
        info = mem.u64(p + 8)
        add  = mem.u64(p + 16)

        sym = 24 * hidword(info)
        t = mem.u8(sym + 4)
        a7 = u64(mem.u64(sym + 8))
        if t == 0xA and mem.u16(sym + 6) != 0:
            p += delta(mem.read(a7, 8))
            a7 = t

        if lodword(info) == 1:
            mem.w64(addr, u64(add))            
        elif lodword(info) == 2:
            mem.w64(addr, u64(a7))
        elif lodword(info) == 3:
            mem.w64(addr, u64(a7 + add))
        elif lodword(info) == 4:
            mem.write(addr, mem.read(a7, int(mem.u64(sym + 16))))
        p += 24
    return mem.status


h=input("Enter 8-byte hex string : ")
if len(h) != 16:
    print("no")
    exit()
mem=Mem('vm.bin', bytes.fromhex(h))
if play(mem):
    print("Wrong")
else:
    print("Correct")
    print(f"Flag is : DIMI{{{h}}}")