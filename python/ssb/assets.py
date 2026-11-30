"""Carregamento (e cache) de sprites, sons e fontes."""
import json
import os
import sys

import pygame

from .constants import ASSETS, PX_PER_UNIT

WEB = sys.platform == "emscripten"       # rodando no navegador (pygbag)


def _audio_name(filename):
    """No navegador só usamos .ogg (o build web converte os .wav/.mp3)."""
    return os.path.splitext(filename)[0] + ".ogg" if WEB else filename


class _Mute:
    """Substituto silencioso quando não há placa de som (ex.: servidor sem áudio)."""

    def play(self, *a, **k):
        pass

    def set_volume(self, *a, **k):
        pass


class Assets:
    def __init__(self):
        with open(os.path.join(ASSETS, "sprites", "_ppu.json")) as f:
            self._ppu = json.load(f)
        self._raw, self._scaled, self._sounds, self._fonts = {}, {}, {}, {}
        self.audio_ok = pygame.mixer.get_init() is not None

    # ---- sprites ------------------------------------------------------------------------------
    def raw(self, name):
        if name not in self._raw:
            path = os.path.join(ASSETS, "sprites", name + ".png")
            self._raw[name] = pygame.image.load(path).convert_alpha()
        return self._raw[name]

    def world_size(self, name, sx=1.0, sy=1.0):
        """Tamanho do sprite em unidades de mundo (pixels da arte / PPU do Unity * escala)."""
        img = self.raw(name)
        ppu = self._ppu.get(name, 100)
        return img.get_width() / ppu * abs(sx), img.get_height() / ppu * abs(sy)

    def sprite(self, name, sx=1.0, sy=1.0, flip=False, px_per_unit=PX_PER_UNIT):
        """Sprite já ampliado para a tela (vizinho mais próximo = pixel art nítida)."""
        key = (name, round(sx, 3), round(sy, 3), flip, round(px_per_unit, 2))
        if key not in self._scaled:
            wu, hu = self.world_size(name, sx, sy)
            size = (max(1, round(wu * px_per_unit)), max(1, round(hu * px_per_unit)))
            img = pygame.transform.scale(self.raw(name), size)      # scale = sem suavização
            if flip:
                img = pygame.transform.flip(img, True, False)
            self._scaled[key] = img
        return self._scaled[key]

    def fitted(self, name, height_px):
        """Imagem redimensionada (suavizada) para uma altura em pixels — usada em telas de UI."""
        key = ("fit", name, height_px)
        if key not in self._scaled:
            img = self.raw(name)
            w = round(img.get_width() * height_px / img.get_height())
            self._scaled[key] = pygame.transform.smoothscale(img, (w, height_px))
        return self._scaled[key]

    # ---- áudio --------------------------------------------------------------------------------
    def sound(self, filename):
        if not self.audio_ok:
            return _Mute()
        if filename not in self._sounds:
            try:
                self._sounds[filename] = pygame.mixer.Sound(os.path.join(ASSETS, "audio", _audio_name(filename)))
            except pygame.error:
                self._sounds[filename] = _Mute()
        return self._sounds[filename]

    def music(self, filename, volume=1.0, loop=True):
        if not self.audio_ok:
            return
        try:
            pygame.mixer.music.load(os.path.join(ASSETS, "audio", _audio_name(filename)))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(-1 if loop else 0)
        except pygame.error:
            pass

    def stop_music(self):
        if self.audio_ok:
            pygame.mixer.music.stop()

    # ---- fontes -------------------------------------------------------------------------------
    def font(self, size, title=False):
        """A fonte "Adventure" é só para títulos; textos longos usam a fonte padrão (acentos!)."""
        key = (size, title)
        if key not in self._fonts:
            if title:
                self._fonts[key] = pygame.font.Font(os.path.join(ASSETS, "fonts", "Adventure.otf"), size)
            elif WEB:                      # sem fontes do sistema no navegador: usa a embutida do pygame
                self._fonts[key] = pygame.font.Font(None, int(size * 1.3))
            else:
                self._fonts[key] = pygame.font.SysFont("dejavusans,arial,helvetica", size, bold=True)
        return self._fonts[key]
