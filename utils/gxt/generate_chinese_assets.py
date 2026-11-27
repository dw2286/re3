import argparse
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CELL = 32
GRID = 64
ATLAS = CELL * GRID
FONT_SIZE = 26
GXT_LIMIT = 0x40000

CUSTOM_CN = {
    'FEL_CHS': '简体中文',
    'FEC_FPS': '第一人称灵敏度',
    'FEM_AS': '自动保存槽位',
    'AUTOSAV': '游戏已自动保存',
    'FLIM_ON': '启用帧数限制',
    'FLIM_OF': '关闭帧数限制',
    'FEC_FRC': '自由镜头',
    'FEC_360': 'Xbox 360 手柄',
    'FEC_DS2': 'DualShock 2 手柄',
    'FEC_DS3': 'DualShock 3 手柄',
    'FEC_DS4': 'DualShock 4 手柄',
    'FEC_NSW': 'Nintendo Switch 手柄',
    'FEC_ONE': 'Xbox One 手柄',
    'FED_FLS': '全屏',
    'FED_MFX': '材质特效',
    'FED_NEO': 'Neo 渲染',
    'FED_WND': '窗口',
    'FEM_HIG': '高',
    'FEM_LOW': '低',
    'FEM_MED': '中',
    'FEM_MOB': '移动版',
    'FEM_NRM': '标准',
    'FEM_SIM': '简易',
    'FEG_MAP': '地图',
    'FEL_ENG': '英语',
    'FEL_FRE': '法语',
    'FEL_GER': '德语',
    'FEL_ITA': '意大利语',
    'FEL_SPA': '西班牙语',
    'FEC_GSL': '第一人称镜头晃动',
    'FEC_SMS': '显示鼠标指针',
    'FEC_VIB': '振动',
    'FEC_IVP': '反转手柄垂直方向',
    'FEC_JDE': '已检测到手柄',
    'FEC_JOD': '检测手柄',
    'FEC_JPR': '按下要使用的手柄上的任意按键…',
    'FEC_TYP': '手柄类型',
    'FED_AAS': '抗锯齿',
    'FED_CLF': '色彩滤镜',
    'FED_MBL': '动态模糊',
    'FED_PRM': '行人边缘光',
    'FED_RGL': '道路光泽',
    'FED_VPL': '车辆渲染管线',
    'FED_WLM': '世界光照贴图',
    'FEL_JAP': '日语',
    'FEL_POL': '波兰语',
    'FEL_RUS': '俄语',
    'FEM_2PR': 'PS2 Alpha 测试',
    'FEM_AUT': '自动',
    'FEM_CAR': '车辆密度',
    'FEM_CSB': '过场边框',
    'FEM_ISL': '地图内存占用',
    'FEM_PED': '行人密度',
    'FED_WIS': '画面比例',
    'FEM_SCF': '显示模式',
    'FEM_SL0': '存盘1空',
    'FEM_TWP': '切换路径点',
    'FESZ_RM': '重试？',
    'FET_AGS': '手柄设置',
}


def parse_gxt(path):
    data = path.read_bytes()
    if len(data) < 16 or data[:4] != b'TKEY':
        raise ValueError('Expected a GTA III GXT file')
    key_size = struct.unpack_from('<I', data, 4)[0]
    text_header = 8 + key_size
    if key_size % 12 or data[text_header:text_header + 4] != b'TDAT':
        raise ValueError('Invalid GXT key table')
    text_size = struct.unpack_from('<I', data, text_header + 4)[0]
    text = data[text_header + 8:]
    if len(text) != text_size or text_size % 2:
        raise ValueError('Invalid GXT text table')

    entries = {}
    for offset, key in struct.iter_unpack('<I8s', data[8:text_header]):
        if offset >= len(text) or offset % 2:
            raise ValueError('Invalid GXT string offset')
        end = offset
        while end < len(text) and text[end:end + 2] != b'\0\0':
            end += 2
        if end == len(text):
            raise ValueError('Unterminated GXT string')
        entries[key.rstrip(b'\0').decode('ascii')] = text[offset:end].decode('utf-16le')
    return entries


def write_gxt(path, entries):
    keys = bytearray()
    text = bytearray()
    for key, value in sorted(entries.items()):
        keys += struct.pack('<I8s', len(text), key.encode('ascii'))
        text += value.encode('utf-16le') + b'\0\0'
    data = struct.pack('<4sI', b'TKEY', len(keys)) + keys
    data += struct.pack('<4sI', b'TDAT', len(text)) + text
    if len(data) > GXT_LIMIT:
        raise ValueError('Chinese GXT exceeds the re3 text buffer')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description='Build the optional re3 Simplified Chinese assets.')
    parser.add_argument('--chinese-gxt', type=Path, required=True, help='Path to wm_lcchs.gxt')
    parser.add_argument('--font', type=Path, required=True, help='Path to the Chinese TTF or TTC font')
    parser.add_argument('--output-dir', type=Path, default=Path('dist'))
    args = parser.parse_args()

    out = args.output_dir
    cn = parse_gxt(args.chinese_gxt)
    cn.update(CUSTOM_CN)
    chars = sorted({ch for text in cn.values() for ch in text if ord(ch) >= 0x80})
    if len(chars) > GRID * GRID - 1:
        raise ValueError(f'{len(chars)} Chinese glyphs exceed atlas capacity')
    if any(ord(ch) >= 0x10000 for ch in chars):
        raise ValueError('The re3 font mapping supports only BMP characters')

    # row major mapping; 0x3f/0x3f is the transparent fallback cell.
    table = bytearray([63, 63]) * 0x10000
    for idx, ch in enumerate(chars):
        row, col = divmod(idx, GRID)
        table[ord(ch)*2] = row
        table[ord(ch)*2+1] = col

    font = ImageFont.truetype(str(args.font), FONT_SIZE)
    normal = Image.new('RGBA', (ATLAS, ATLAS), (0, 0, 0, 0))
    slant = Image.new('RGBA', (ATLAS, ATLAS), (0, 0, 0, 0))
    for idx, ch in enumerate(chars):
        row, col = divmod(idx, GRID)
        tile = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
        d = ImageDraw.Draw(tile)
        box = d.textbbox((0, 0), ch, font=font)
        w, h = box[2]-box[0], box[3]-box[1]
        x = (CELL - w)//2 - box[0]
        y = (CELL - h)//2 - box[1]
        d.text((x, y), ch, font=font, fill=(255, 255, 255, 255))
        normal.alpha_composite(tile, (col*CELL, row*CELL))
        # Horizontal shear around the tile centre, clipped to the cell.
        sheared = tile.transform(
            (CELL, CELL),
            Image.Transform.AFFINE,
            (1.0, 0.20, -CELL*0.10, 0.0, 1.0, 0.0),
            resample=Image.Resampling.BICUBIC,
        )
        slant.alpha_composite(sheared, (col*CELL, row*CELL))

    (out / 'data').mkdir(parents=True, exist_ok=True)
    (out / 'models').mkdir(parents=True, exist_ok=True)
    write_gxt(out / 'TEXT/chinese.gxt', cn)
    (out / 'data/Chinese.dat').write_bytes(table)
    normal.save(out / 'models/chs_normal.png', optimize=True)
    slant.save(out / 'models/chs_slant.png', optimize=True)


if __name__ == '__main__':
    main()
