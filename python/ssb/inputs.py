"""Entrada: teclado (setas/WASD + espaço) e controle (analógico + botão A). Esc pausa."""
import pygame

DEADZONE = 0.3


class InputState:
    """Estado de entrada de UM passo da simulação."""

    def __init__(self, axis=0.0, jump_pressed=False, jump_released=False):
        self.axis, self.jump_pressed, self.jump_released = axis, jump_pressed, jump_released


class InputReader:
    """Lê eventos do pygame e entrega um InputState por passo fixo.

    Os "toques" (apertou/soltou o pulo) acontecem no meio de um quadro e podem ser vistos por vários
    passos da simulação; por isso são entregues só no primeiro passo (equivale ao GetButtonDown).
    """

    def __init__(self):
        self._pressed = self._released = False
        self.joy = None
        pygame.joystick.init()
        if pygame.joystick.get_count():
            self.joy = pygame.joystick.Joystick(0)

    def feed(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self._pressed = True
        elif event.type == pygame.KEYUP and event.key == pygame.K_SPACE:
            self._released = True
        elif event.type == pygame.JOYBUTTONDOWN and event.button == 0:
            self._pressed = True
        elif event.type == pygame.JOYBUTTONUP and event.button == 0:
            self._released = True

    def poll(self):
        keys = pygame.key.get_pressed()
        axis = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        if axis == 0 and self.joy is not None:
            v = self.joy.get_axis(0)
            axis = (1 if v > 0 else -1) if abs(v) > DEADZONE else 0
        st = InputState(float(axis), self._pressed, self._released)
        self._pressed = self._released = False
        return st
