"""Bottom-of-screen hotbar with selectable slots and drag-and-drop."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from game.constants import COLOR_UI_BG, SCREEN_HEIGHT, SCREEN_WIDTH

SLOT_COUNT = 9
SLOT_SIZE = 58
SLOT_GAP = 6


@dataclass
class Item:
    """An item that can live in a hotbar slot."""

    id: str
    name: str
    icon: pygame.Surface


class Hotbar:
    def __init__(self) -> None:
        self.slots: list[Item | None] = [None] * SLOT_COUNT
        self.selected = 0
        self.dragging_index: int | None = None

        total_w = SLOT_COUNT * SLOT_SIZE + (SLOT_COUNT - 1) * SLOT_GAP
        self.start_x = (SCREEN_WIDTH - total_w) // 2
        self.y = SCREEN_HEIGHT - SLOT_SIZE - 12

    # --- slot geometry -----------------------------------------------------
    def slot_rect(self, index: int) -> pygame.Rect:
        x = self.start_x + index * (SLOT_SIZE + SLOT_GAP)
        return pygame.Rect(x, self.y, SLOT_SIZE, SLOT_SIZE)

    def slot_at(self, pos: tuple[int, int]) -> int | None:
        for i in range(SLOT_COUNT):
            if self.slot_rect(i).collidepoint(pos):
                return i
        return None

    # --- items -------------------------------------------------------------
    def set_item(self, index: int, item: Item | None) -> None:
        self.slots[index] = item

    def selected_item(self) -> Item | None:
        return self.slots[self.selected]

    def select(self, index: int) -> None:
        if 0 <= index < SLOT_COUNT:
            self.selected = index

    # --- mouse interaction -------------------------------------------------
    def is_over(self, pos: tuple[int, int]) -> bool:
        return self.slot_at(pos) is not None

    def start_drag(self, pos: tuple[int, int]) -> bool:
        """Begin dragging the item under the cursor. Returns True if started."""
        index = self.slot_at(pos)
        if index is not None and self.slots[index] is not None:
            self.dragging_index = index
            return True
        return False

    def drop(self, pos: tuple[int, int]) -> None:
        """Drop a dragged item, swapping it into the target slot."""
        if self.dragging_index is None:
            return
        target = self.slot_at(pos)
        if target is not None and target != self.dragging_index:
            src = self.dragging_index
            self.slots[src], self.slots[target] = self.slots[target], self.slots[src]
        self.dragging_index = None

    # --- rendering ---------------------------------------------------------
    def _draw_icon(self, screen: pygame.Surface, item: Item, rect: pygame.Rect) -> None:
        icon = item.icon
        scale = min((SLOT_SIZE - 10) / icon.get_width(), (SLOT_SIZE - 10) / icon.get_height())
        scaled = pygame.transform.smoothscale(
            icon, (max(1, int(icon.get_width() * scale)), max(1, int(icon.get_height() * scale)))
        )
        screen.blit(scaled, scaled.get_rect(center=rect.center))

    def draw(self, screen: pygame.Surface, font: pygame.font.Font, mouse_pos: tuple[int, int]) -> None:
        for i in range(SLOT_COUNT):
            rect = self.slot_rect(i)
            panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            panel.fill(COLOR_UI_BG)
            screen.blit(panel, rect.topleft)

            border_color = (255, 220, 80) if i == self.selected else (120, 120, 130)
            border_width = 3 if i == self.selected else 1
            pygame.draw.rect(screen, border_color, rect, border_width)

            number = font.render(str(i + 1), True, (180, 180, 190))
            screen.blit(number, (rect.x + 4, rect.y + 2))

            item = self.slots[i]
            if item is not None and i != self.dragging_index:
                self._draw_icon(screen, item, rect)

        # Draw the dragged item following the cursor.
        if self.dragging_index is not None:
            item = self.slots[self.dragging_index]
            if item is not None:
                ghost = pygame.Rect(0, 0, SLOT_SIZE, SLOT_SIZE)
                ghost.center = mouse_pos
                self._draw_icon(screen, item, ghost)
