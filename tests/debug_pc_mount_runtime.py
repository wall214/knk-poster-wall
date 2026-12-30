# -*- coding: utf-8 -*-
"""PC 海报墙挂载盘运行态 debug 验证：BGM/切集/滑块/原生mpv/快进/ESC/恢复"""
import os, sys
sys.path.insert(0, r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test')
import test_v3_features as t3

SHOT = r'C:\Users\熊天宇\WorkBuddy\2026-12-29-21-56-37\native_test'

BD1_ITEMS = [(f'EP{i:02d}', f'assets/bgm/EP{i:02d}.mp3') for i in range(1, 6)]
BD2_ITEMS = [(f'EP{i:02d}', f'assets/bgm/EP{i:02d}.mp3') for i in range(6, 9)]

t3.test_bgm_and_player('E:', 'BD1_dbgmount', 9233, BD1_ITEMS, shot_dir=SHOT)
t3.test_bgm_and_player('G:', 'BD2_dbgmount', 9234, BD2_ITEMS, shot_dir=SHOT)
print('=== PC MOUNT RUNTIME DEBUG ALL PASSED ===')
