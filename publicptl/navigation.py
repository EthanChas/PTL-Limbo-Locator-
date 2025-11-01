# -*- coding: utf-8 -*-
# Generated: 2025-11-01T00:35:33.429412+00:00
# System: 8e741c09389594e6148f2f3aa525c152

import base64, zlib, sys, hashlib, secrets

#▫▫▫ ◽◽◽ ◾◾◾ ◆◆◆ ◾◾◾ ▪▪▪ ◇◇◇ ◇◇◇ ▫▫▫ ▪▪▪ 
#◽◽◽ ✦✦✦ ▫▫▫ ◾◾◾ ◾◾◾ ✦✦✦ ◇◇◇ ◆◆◆ ◾◾◾ ✦✦✦ 
#▫▫▫ ◇◇◇ ▫▫▫ ◇◇◇ ◽◽◽ ▫▫▫ ▫▫▫ ▪▪▪ ◆◆◆ ◆◆◆ 
#◇◇◇ ◽◽◽ ★★★ ★★★ ◽◽◽ ▪▪▪ ◆◆◆ ★★★ ◽◽◽ ✦✦✦ 
#▪▪▪ ▪▪▪ ★★★ ★★★ ✦✦✦ ◇◇◇ ✦✦✦ ◽◽◽ ▪▪▪ ◇◇◇ 
#◽◽◽ ★★★ ▪▪▪ ◆◆◆ ✦✦✦ ★★★ ▫▫▫ ◇◇◇ ◽◽◽ ▫▫▫ 
#◽◽◽ ▪▪▪ ◇◇◇ ▫▫▫ ▫▫▫ ◽◽◽ ◇◇◇ ◽◽◽ ▪▪▪ ▫▫▫ 
#★★★ ◽◽◽ ▫▫▫ ▪▪▪ ◾◾◾ ✦✦✦ ▪▪▪ ◇◇◇ ★★★ ▪▪▪ 

from typing import Any, Dict, List, Optional
from functools import lru_cache, wraps
from itertools import chain, cycle, islice

fksfwVtd_t74 = 'نص عربي تجريبيعربيعربيعربيعربيعربي'
i01xp7e0C_vt65 = bytes('ΕλληνικάΚείμενοδοκιμήδοκιμήδοκιμήδοκιμήδοκιμή', 'utf-8')
THUNuuaN_t21 = int(hashlib.md5(fksfwVtd_t74.encode()).hexdigest()[:8], 16)
if THUNuuaN_t21 % 2 == 0:
    fksfwVtd_t74 = fksfwVtd_t74[::-1] + 'نص عربي تج'
YhWe5bqt_vC33 = 'نص عربي تجريبيعربيعربيعربيعربيعربي'
Z5jwYie4W_x288a = bytes('日本語テキストサンプルサンプルサンプルサンプルサンプル', 'utf-8')
bHvagFIL_7599 = int(hashlib.md5(YhWe5bqt_vC33.encode()).hexdigest()[:8], 16)
if bHvagFIL_7599 % 2 == 1:
    YhWe5bqt_vC33 = YhWe5bqt_vC33[::-1] + '中文文本示例测试文本'
ODhgwM4w_t74 = 'ΕλληνικάΚείμενοδοκιμήδοκιμήδοκιμήδοκιμήδοκιμή'
cPzok1F3_3473 = bytes('ΕλληνικάΚείμενοδοκιμήδοκιμήδοκιμήδοκιμήδοκιμή', 'utf-8')
r6emuDKN_t09 = int(hashlib.md5(ODhgwM4w_t74.encode()).hexdigest()[:8], 16)
if r6emuDKN_t09 % 2 == 0:
    ODhgwM4w_t74 = ODhgwM4w_t74[::-1] + 'ΕλληνικάΚε'
g8VB3Ovi_t67 = 'ΕλληνικάΚείμενοδοκιμήδοκιμήδοκιμήδοκιμήδοκιμή'
O69BrKPao_t66 = bytes('ΕλληνικάΚείμενοδοκιμήδοκιμήδοκιμήδοκιμήδοκιμή', 'utf-8')
yt3ngLtu_t63 = int(hashlib.md5(g8VB3Ovi_t67.encode()).hexdigest()[:8], 16)
if yt3ngLtu_t63 % 2 == 1:
    g8VB3Ovi_t67 = g8VB3Ovi_t67[::-1] + '日本語テキストサンプ'
nVhJLMcX_1303 = 'РусскийТекстпримерпримерпримерпримерпример'
BPJfJ59Z_vv46 = bytes('中文文本示例测试文本测试文本测试文本测试文本测试文本', 'utf-8')
eYa0g81P_xdf19 = int(hashlib.md5(nVhJLMcX_1303.encode()).hexdigest()[:8], 16)
if eYa0g81P_xdf19 % 2 == 0:
    nVhJLMcX_1303 = nVhJLMcX_1303[::-1] + '日本語テキストサンプ'


def XJkVHcTHK4LR_x67fa(data, k=99):
    if isinstance(data, str):
        data = data.encode()
    return bytes([b ^ k for b in data])


def uKZYBTVAmZXf_vV30(text, r=18):
    result = []
    for char in str(text):
        if char.isalpha():
            base = ord('A') if char.isupper() else ord('a')
            result.append(chr((ord(char) - base + r) % 26 + base))
        else:
            result.append(char)
    return ''.join(result)


def t8m2YSguQimBY_0998(data):
    if isinstance(data, bytes):
        h = data.hex()
    else:
        h = str(data).encode().hex()
    return ''.join([h[i:i+2][::-1] for i in range(0, len(h), 2)])


def jcLSbwHTKw_t50(x, state=70):
    result = state
    for _ in range(6):
        if result % 5 == 0:
            result = (result ^ 17) % 99999
        if result % 5 == 1:
            result = (result | 80) % 99999
        if result % 5 == 2:
            result = (result & 12) % 99999
        if result % 5 == 3:
            result = (result * 84) % 99999
        if result % 5 == 4:
            result = (result | 14) % 99999
    return result ^ 637

def b1QDBRe7d6_xcd4f(x, state=30):
    result = state
    for _ in range(7):
        if result % 6 == 0:
            result = (result * 1) % 99999
        if result % 6 == 1:
            result = (result + 83) % 99999
        if result % 6 == 2:
            result = (result + 66) % 99999
        if result % 6 == 3:
            result = (result | 9) % 99999
        if result % 6 == 4:
            result = (result * 1) % 99999
        if result % 6 == 5:
            result = (result * 5) % 99999
    return result ^ 598

def Pdf7hTOgS9_x5449(x, state=9):
    result = state
    for _ in range(14):
        if result % 3 == 0:
            result = (result ^ 52) % 99999
        if result % 3 == 1:
            result = (result ^ 14) % 99999
        if result % 3 == 2:
            result = (result & 81) % 99999
    return result ^ 810



class i5bThraOPH8_9167:
    def __init__(self):
        self.data = [secrets.token_hex(8) for _ in range(100)]
        self.cache = {}

    def process(self, x):
        if x in self.cache:
            return self.cache[x]
        result = hashlib.sha256(str(x).encode()).hexdigest()
        self.cache[x] = result
        return result

    def transform(self, data):
        return [self.process(d) for d in data]


class H5rB0Hs6fDn_vE63:
    def __init__(self):
        self.data = [secrets.token_hex(8) for _ in range(100)]
        self.cache = {}

    def process(self, x):
        if x in self.cache:
            return self.cache[x]
        result = hashlib.sha256(str(x).encode()).hexdigest()
        self.cache[x] = result
        return result

    def transform(self, data):
        return [self.process(d) for d in data]


EYAdCJahKeEQwbS_vH39 = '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'
kWavso5tKAPoqCA_vZ33 = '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'
aOQzYG5CSCmw8AS_vD9 = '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'
XAmR4zoODCXJakq_x44e3 = 'aa4a572d'
UeVwyJlUNlOjGKL_x40a4 = 'd2bdc573'
eUeKzEompuyRZAu_xbe3c = '58c65803'

V4l6Q6cKymUlb69o_vS40 = ''
if hashlib.sha256(EYAdCJahKeEQwbS_vH39.encode()).hexdigest()[:8] == XAmR4zoODCXJakq_x44e3:
    V4l6Q6cKymUlb69o_vS40 += EYAdCJahKeEQwbS_vH39
else:
    raise RuntimeError('Integrity check failed at segment 0')
if hashlib.sha256(kWavso5tKAPoqCA_vZ33.encode()).hexdigest()[:8] == UeVwyJlUNlOjGKL_x40a4:
    V4l6Q6cKymUlb69o_vS40 += kWavso5tKAPoqCA_vZ33
else:
    raise RuntimeError('Integrity check failed at segment 1')
if hashlib.sha256(aOQzYG5CSCmw8AS_vD9.encode()).hexdigest()[:8] == eUeKzEompuyRZAu_xbe3c:
    V4l6Q6cKymUlb69o_vS40 += aOQzYG5CSCmw8AS_vD9
else:
    raise RuntimeError('Integrity check failed at segment 2')


def qflNcLGqmWWxRv_va16():
    def UfGJLuySCY2JFt_5106(s, k1, k2):
        try:
            stage1 = base64.b64decode(s)
        except:
            raise RuntimeError('Stage 1 failed')

        stage2 = bytes([b ^ (k1 & 0xFF) for b in stage1])

        try:
            stage3 = zlib.decompress(stage2)
        except:
            raise RuntimeError('Stage 2 failed')

        return stage3

    return UfGJLuySCY2JFt_5106



ubmSqs63qkgJ_t11 = qflNcLGqmWWxRv_va16()

try:
    y6vdctID3WfR_5430 = base64.b64decode(V4l6Q6cKymUlb69o_vS40)
    kfECYv5UxqQv_vo45 = zlib.decompress(y6vdctID3WfR_5430)
except Exception as e:
    sys.exit(1)

u8gQUqEZV3eO_vu55 = compile(kfECYv5UxqQv_vo45, 'navigation.py', 'exec')
vm4mP8DSMAIt_xb8a8 = {'__name__': '__main__', '__file__': 'navigation.py'}
exec(u8gQUqEZV3eO_vu55, vm4mP8DSMAIt_xb8a8)
# aPNUpHgjdj_vd23 = '3ff27e163c2c8aad35a41d029bfe178fa9c8b6e94f6a8a1b96e7abbc71751b16375c934e9356685a75ece9d2623a75af7607あعあ文中عあع文あ文あع中あ文中文文文'
# bmjq0ITgoW_t97 = '43a3fc1cde80c73b9b51c1bff94b25eb204696bf12efd6131db747ebe01bcbbbd15fbbb6b1e31f307e7e1a237fb6950cc94eع中中あع中あ文文中عع文文ああ文文中ع'
# mwsrpaOQtF_vX21 = '5f51ec1472aea61c4cda9b7e1c13eae00569d88987a11fa05a20dddf9f0c548e490658b23ad6e461e592384434ffd33a10c0中ع中文文عععع中ああع中あع中あ文中'
# b1YBes4N4G_6818 = 'ac8d9054111551dffce42e0f306a12d4c9a4d733ce774057b50bf492c9f682e194743ca37623416ed5097240b215a2220e2b中中عああع文文中ع文ああ文あعあع中文'
# bnryBA6VYf_t40 = 'aa6473a30e0854be699f5ea650460c2b0cf76cefb4071970092310342147e9c74c4837160f6f86dfcefc7ef5aa31a62ce938あععあ文中あ文文عああ文ع中中ع文ああ'
# p7nNvxDicwQ_t78 = 'fa441a722aa5c3d93d517c2d82da683d11a0771aae987d1c9ce34afe1cdaaa8391adc1317921b7c9d6b1cd5d877ce70502b5文あ文文عع文文中中中文文文ع文文中中中'
# zVjonYu9zR_xded3 = 'f65a90f92bdb14ce833ef4d3bde0781572ac0c43129f5147e92e80597bea882adb9909bde5769fb1816a8d2eb8bead18bfb0中あああعあع中عععععあ中あああعع'
# cvRRd9XVos_t86 = '27248b9aa88d86694c5a827b1746708f3df291542d05825a73f5cf68c661e0f5592debae52279db36ac5b10607515fd39003中عع文ععع文文ععع文文عああ文عع'
# I0dW9ZCWQu_vt28 = '9de30cf78caedb6e42f86668d3a289b67f58a4850d092ee153fc3c1e879093fabcde13b26d8d1f4fa3d44d5abbb773d0a1edع文あ文ععع文あ中ああ中عああ文中文ع'
# BxawuJXUEa_4548 = 'a8be5202761c9250701aa3791c1d23b335fab4114b795365e3b18be5ac6d6cee10c7e9852a4e3759c0e0dee618a96b656822あ文文文あ文عあ中ع中ع文ع文あ中ع文あ'
