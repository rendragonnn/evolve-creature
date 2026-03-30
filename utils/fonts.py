# utils/fonts.py
import pygame
import os

_fonts = {}
_sys_init = False

def get_font(size, monospace=False):
    global _sys_init
    if not _sys_init:
        pygame.font.init()
        _sys_init = True
        
    key = (size, monospace)
    if key not in _fonts:
        try:
            if monospace:
                font = pygame.font.SysFont("consolas, courier, monospace", size)
            else:
                font = pygame.font.SysFont("arial, sans-serif", size)
            _fonts[key] = font
        except:
            _fonts[key] = pygame.font.Font(None, size)
    return _fonts[key]
