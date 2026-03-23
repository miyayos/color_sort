import pyxel
import random
from copy import deepcopy

# ゲーム設定
TUBE_COUNT = 8
COLOR_COUNT = 6
TUBE_DEPTH = 4
EMPTY_TUBES = 2

# チューブの描画設定
TUBE_W = 24
TUBE_H = 76
BALL_H = 18
TUBE_MARGIN = 10
START_X = 10
ROW1_Y = 36
ROW2_Y = 132

# ボタン設定
BTN_W = 54
BTN_H = 14
BTN_Y_OFFSET = 10

# 画面サイズ
SCREEN_W = START_X * 2 + 4 * TUBE_W + 3 * TUBE_MARGIN        # 146px
SCREEN_H = ROW2_Y + TUBE_H + BTN_Y_OFFSET + BTN_H + 12       # 244px

# ボタン座標
BTN_Y = ROW2_Y + TUBE_H + BTN_Y_OFFSET
UNDO_BTN_X = 8
RESET_BTN_X = SCREEN_W - BTN_W - 8

# Pyxelカラーパレット
BALL_COLORS = [8, 9, 10, 11, 14, 15]
COLOR_NAMES = ["赤", "橙", "黄", "緑", "水", "桃"]


def make_tubes():
    balls = []
    for color in range(COLOR_COUNT):
        balls.extend([color] * TUBE_DEPTH)
    random.shuffle(balls)
    tubes = []
    for i in range(COLOR_COUNT):
        tubes.append(balls[i * TUBE_DEPTH:(i + 1) * TUBE_DEPTH])
    for _ in range(EMPTY_TUBES):
        tubes.append([])
    return tubes


def is_solved(tubes):
    for tube in tubes:
        if len(tube) == 0:
            continue
        if len(tube) != TUBE_DEPTH or len(set(tube)) != 1:
            return False
    return True


def can_pour(src, dst):
    if not src:
        return False
    if len(dst) >= TUBE_DEPTH:
        return False
    if not dst:
        return True
    return src[-1] == dst[-1]


def pour(src, dst):
    color = src[-1]
    while src and src[-1] == color and len(dst) < TUBE_DEPTH:
        dst.append(src.pop())


def hit_button(mx, my, bx, by, bw, bh):
    return bx <= mx <= bx + bw and by <= my <= by + bh


class App:
    def __init__(self):
        pyxel.init(SCREEN_W, SCREEN_H, title="カラーソートパズル", fps=60, display_scale=2)
        pyxel.mouse(True)
        pyxel.gamepad = 0
        self.reset()
        pyxel.run(self.update, self.draw)

    def reset(self):
        self.tubes = make_tubes()
        self.selected = None
        self.history = []
        self.solved = False
        self.move_count = 0
        self.anim_timer = 0
        self.btn_flash = None  # ("undo"|"reset", timer)

    def get_tube_rect(self, idx):
        col = idx % 4
        row = idx // 4
        x = START_X + col * (TUBE_W + TUBE_MARGIN)
        y = ROW1_Y if row == 0 else ROW2_Y
        return x, y

    def get_tube_at(self, mx, my):
        for i in range(TUBE_COUNT):
            x, y = self.get_tube_rect(i)
            if x - 2 <= mx <= x + TUBE_W + 2 and y - 10 <= my <= y + TUBE_H + 2:
                return i
        return None

    def do_undo(self):
        if self.history:
            self.tubes = self.history.pop()
            self.selected = None
            self.move_count = max(0, self.move_count - 1)
            self.btn_flash = ("undo", 10)

    def do_reset(self):
        self.reset()
        self.btn_flash = ("reset", 10)

    def update(self):
        self.anim_timer += 1

        # ボタンフラッシュ更新
        if self.btn_flash:
            name, t = self.btn_flash
            self.btn_flash = (name, t - 1) if t > 1 else None

        # キーボードも継続サポート
        if pyxel.btnp(pyxel.KEY_R):
            self.do_reset()
            return
        if pyxel.btnp(pyxel.KEY_Z):
            self.do_undo()
            return

        if pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT):
            mx, my = pyxel.mouse_x, pyxel.mouse_y

            # Undoボタン
            if hit_button(mx, my, UNDO_BTN_X, BTN_Y, BTN_W, BTN_H):
                self.do_undo()
                return

            # Resetボタン
            if hit_button(mx, my, RESET_BTN_X, BTN_Y, BTN_W, BTN_H):
                self.do_reset()
                return

            if self.solved:
                return

            # チューブ操作
            clicked = self.get_tube_at(mx, my)
            if clicked is not None:
                if self.selected is None:
                    if self.tubes[clicked]:
                        self.selected = clicked
                else:
                    if clicked == self.selected:
                        self.selected = None
                    elif can_pour(self.tubes[self.selected], self.tubes[clicked]):
                        self.history.append(deepcopy(self.tubes))
                        pour(self.tubes[self.selected], self.tubes[clicked])
                        self.selected = None
                        self.move_count += 1
                        if is_solved(self.tubes):
                            self.solved = True
                    else:
                        self.selected = clicked if self.tubes[clicked] else None

    def draw_button(self, label, bx, by, flash_name):
        is_flash = self.btn_flash and self.btn_flash[0] == flash_name
        bg     = 7  if is_flash else 5
        fg     = 0  if is_flash else 7
        border = 6  if is_flash else 13

        pyxel.rect(bx, by, BTN_W, BTN_H, bg)
        pyxel.rectb(bx, by, BTN_W, BTN_H, border)
        tx = bx + (BTN_W - len(label) * 4) // 2
        ty = by + (BTN_H - 5) // 2
        pyxel.text(tx, ty, label, fg)

    def draw_tube(self, idx):
        x, y = self.get_tube_rect(idx)
        tube = self.tubes[idx]
        is_sel = (self.selected == idx)
        offset_y = -6 if is_sel else 0

        border_col = 10 if is_sel else 7
        pyxel.line(x, y + offset_y, x, y + TUBE_H + offset_y, border_col)
        pyxel.line(x + TUBE_W, y + offset_y, x + TUBE_W, y + TUBE_H + offset_y, border_col)
        pyxel.line(x, y + TUBE_H + offset_y, x + TUBE_W, y + TUBE_H + offset_y, border_col)
        pyxel.rect(x + 1, y + 1 + offset_y, TUBE_W - 1, TUBE_H - 1, 1)

        for i, color in enumerate(tube):
            by = y + TUBE_H - (i + 1) * BALL_H + offset_y
            c = BALL_COLORS[color]
            pyxel.rect(x + 2, by + 1, TUBE_W - 3, BALL_H - 2, c)
            pyxel.line(x + 3, by + 2, x + TUBE_W - 4, by + 2, 7)

        if is_sel:
            ax = x + TUBE_W // 2
            ay = y + offset_y - 4
            pyxel.tri(ax - 4, ay, ax + 4, ay, ax, ay - 6, 10)

        if len(tube) == TUBE_DEPTH and len(set(tube)) == 1:
            cx = x + TUBE_W // 2
            cy = y + TUBE_H + 5
            pyxel.line(cx - 4, cy, cx - 1, cy + 4, 11)
            pyxel.line(cx - 1, cy + 4, cx + 5, cy - 3, 11)

    def draw(self):
        pyxel.cls(0)

        # タイトル
        pyxel.text(18, 4, "COLOR SORT PUZZLE", 7)
        pyxel.text(10, 13, "Tap a tube to sort colors!", 13)

        # チューブ
        for i in range(TUBE_COUNT):
            self.draw_tube(i)

        # 手数表示
        pyxel.text(8, BTN_Y - 10, f"MOVES: {self.move_count}", 7)

        # 選択中の色表示
        if self.selected is not None:
            tube = self.tubes[self.selected]
            if tube:
                cname = COLOR_NAMES[tube[-1]]
                pyxel.text(80, BTN_Y - 10, f"選択:{cname}", BALL_COLORS[tube[-1]])

        # Undo / Reset ボタン
        undo_label = f"Undo({len(self.history)})" if self.history else "Undo"
        self.draw_button(undo_label, UNDO_BTN_X, BTN_Y, "undo")
        self.draw_button("Reset", RESET_BTN_X, BTN_Y, "reset")

        # クリア画面
        if self.solved:
            for i in range(0, SCREEN_W, 4):
                for j in range(0, SCREEN_H, 4):
                    if (i + j) % 8 == 0:
                        pyxel.pset(i, j, 0)

            pw, ph = 130, 70
            px = (SCREEN_W - pw) // 2
            py = (SCREEN_H - ph) // 2
            pyxel.rect(px, py, pw, ph, 1)
            pyxel.rectb(px, py, pw, ph, 11)
            pyxel.rectb(px + 1, py + 1, pw - 2, ph - 2, 10)

            if (self.anim_timer // 20) % 2 == 0:
                pyxel.text(px + 22, py + 12, "PUZZLE CLEARED!", 10)
            pyxel.text(px + 18, py + 28, f"Moves: {self.move_count}", 7)
            pyxel.text(px + 8, py + 44, "Tap [Reset] to play again", 13)

            stars = [(px + 10, py + 10), (px + pw // 2, py + 5), (px + pw - 15, py + 10)]
            for sx, sy in stars:
                offset = (self.anim_timer // 10) % 4
                pyxel.text(sx, sy - offset, "*", 9)


App()
