# TECHNICAL SPECIFICATION: MINI WAR (1D LANE DEFENSE)

## 1. Tech Stack & Constraints
- **Language:** Python 3.10+
- **Library:** `pygame-ce` (Community Edition)
- **Web Compatibility:** Bắt buộc dùng `asyncio` trong `main.py` (`await asyncio.sleep(0)`) để tương thích xuất web qua `pygbag`.
- **Resolution & FPS:** `1000x500`, cố định `60 FPS`, sử dụng `dt` (delta time tính bằng giây) cho mọi phép tính di chuyển và cooldown.
- **Architecture:** Tuân thủ OOP và SOLID (đặc biệt Single Responsibility & Open/Closed). Tách biệt hoàn toàn Data (`config.py`), Entities (`entities/`), và Logic (`systems/`).
- **Error Handling:** `AssetManager` bắt buộc có cơ chế **Fallback** (nếu thiếu ảnh hoặc lỗi load file, tự động vẽ `pygame.Rect` màu đại diện để game không bao giờ crash).

---

## 2. Project Directory Structure

    mini_war/
    ├── main.py                 # Entry point, async game loop, event handling, UI render
    ├── config.py               # Constants, colors, UNIT_STATS, economy settings
    ├── spec.md                 # Tài liệu đặc tả kỹ thuật này
    ├── assets/                 # Thư mục chứa toàn bộ tài nguyên (Agent tự quét tên file thực tế)
    │   ├── bg.*                # Ảnh nền (scale về 1000x500)
    │   ├── base_player.*       # Nhà chính phe Player (bên trái)
    │   ├── base_enemy.*        # Nhà chính phe AI (bên phải)
    │   ├── melee/              # Sprite lính Kiếm sĩ (walk, attack)
    │   ├── ranger/             # Sprite lính Cung thủ (walk, attack)
    │   ├── tank/               # Sprite lính Khiên sắt (walk, attack)
    │   └── bgm.ogg             # Nhạc nền (loop vô hạn, volume 0.4)
    ├── entities/
    │   ├── base.py             # Class Base
    │   ├── unit.py             # Class Unit (FSM: MOVE, ATTACK, DEAD)
    │   └── projectile.py       # Class Projectile (mũi tên / thiên thạch)
    └── systems/
        ├── asset_manager.py    # Load, cache, resize, flip ảnh + fallback Rect
        ├── combat.py           # Tìm mục tiêu 1D trục X, tính sát thương, Ultimate
        └── spawner.py          # Cooldown mua lính của Player & Wave AI

---

## 3. Game Parameters (`config.py`)
- **Mặt đất (Ground Y):** `GROUND_Y = 425` (chân của mọi `Unit` và `Base` phải đặt khớp lên tọa độ Y này).
- **Kinh tế:** Vàng khởi điểm `50`, tự động tăng `+5 vàng/giây`. Diệt địch nhận thưởng bằng `50%` giá mua của lính đó.
- **Nhà chính (`Base`):** `HP = 1000`, Player ở `x = 20`, Enemy ở `x = 880` (width ~100px).
- **Ultimate (Mưa Thiên Thạch - Phím `Space`):** Cooldown `20s`, gây `80` sát thương diện rộng lên toàn bộ lính địch trên sân + hiệu ứng rung màn hình (Screen Shake) nhẹ trong `0.3s`.

### Bảng chỉ số đơn vị (`UNIT_STATS`)
| Key | Phím | Cost | HP | Damage | Range (px) | Speed (px/s) | Attack CD (s) | Spawn CD (s) | Kích thước (W×H) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `melee` | `1` | 15 | 100 | 15 | 35 | 80 | 1.0 | 1.5 | 48×48 |
| `ranger` | `2` | 25 | 60 | 20 | 180 | 70 | 1.5 | 2.5 | 48×48 |
| `tank` | `3` | 40 | 250 | 10 | 35 | 50 | 1.2 | 4.0 | 64×64 |

---

## 4. Core Architecture & Class Contracts

### A. `AssetManager` (`systems/asset_manager.py`)
- Quét thư mục `assets/` khi khởi tạo để map đúng tên file thực tế.
- **Scaling:** Resize ảnh theo kích thước quy định trong `config.py`.
- **Flipping:** Tự động tạo bản lật ngang (`pygame.transform.flip(img, True, False)`) cho phe Enemy (`team == "enemy"`).
- **Color Key:** Nếu ảnh nhà chính/lính có nền trắng/xanh đơn sắc chưa tách, hỗ trợ `set_colorkey` nếu cần.
- **Audio:** Load `assets/bgm.ogg` (bọc trong `try/except` để không crash nếu thiếu file).

### B. `Unit` (`entities/unit.py`)
- **Attributes:** `team` (`"player"` | `"enemy"`), `unit_type`, `x`, `y` (`GROUND_Y`), `hp`, `max_hp`, `state` (`"MOVE"`, `"ATTACK"`, `"DEAD"`), `attack_timer`, `anim_timer`, `frame_index`.
- **Logic (FSM):**
  - `MOVE`: Cộng/trừ `x += direction * speed * dt` (`direction = 1` cho Player, `-1` cho Enemy).
  - `ATTACK`: Đứng yên. Khi `attack_timer <= 0`, gây sát thương lên mục tiêu gần nhất (hoặc bắn `Projectile` nếu là `ranger`) và reset `attack_timer = attack_cd`.
  - `DEAD`: Đánh dấu để xóa khỏi danh sách và cộng vàng cho phe kia.
- **Render:** Vẽ sprite hiện tại (hoặc fallback Rect) + thanh máu nhỏ phía trên đầu (chỉ hiện khi `hp < max_hp`).

### C. `CombatSystem` (`systems/combat.py`)
- **Tìm mục tiêu 1D:** Với mỗi `Unit`, tìm đối thủ (`Unit` hoặc `Base` phe kia) có khoảng cách trục X gần nhất nằm trong `attack_range` phía trước mặt.
  - Nếu có mục tiêu → chuyển `unit.state = "ATTACK"`.
  - Nếu không có → chuyển `unit.state = "MOVE"`.
- **Ultimate:** Khi kích hoạt, tạo hiệu ứng thiên thạch rơi từ trên xuống và trừ máu toàn bộ lính phe Enemy.

### D. `SpawnerSystem` (`systems/spawner.py`)
- **Player:** Kiểm tra đủ vàng + hết cooldown phím `1, 2, 3` thì spawn `Unit` tại cửa nhà chính Player.
- **AI Enemy:** Tự động spawn lính ngẫu nhiên theo timer. Ban đầu `4.0s/lính`, mỗi `30s` giảm thời gian chờ xuống `0.5s` (tối thiểu `1.5s/lính`) để tăng độ khó.

---

## 5. UI & Game States (`main.py`)
- **States:** `MENU` (nhấn Enter/Click để chơi) → `PLAYING` → `GAME_OVER` (hiện Thắng/Thua + nút Chơi lại).
- **HUD tối giản (trên cùng màn hình):**
  - Góc trái: Số Vàng hiện tại + 3 ô hiển thị phím `1`, `2`, `3` (kèm thanh cooldown tối màu đè lên khi đang hồi chiêu) + trạng thái Ultimate (`Space`).
  - Phía trên 2 nhà chính: Thanh máu `Base` rõ ràng.

---

## 6. Execution Plan (Làm tuần tự từng Phase)
- **Phase 1 (Core & Asset Scan):** Quét thư mục `assets/` để nắm chính xác tên file/cấu trúc thư mục thực tế. Tạo `config.py`, `systems/asset_manager.py`, `entities/base.py`, `entities/unit.py`.
- **Phase 2 (Systems):** Tạo `entities/projectile.py`, `systems/combat.py`, `systems/spawner.py`.
- **Phase 3 (Integration & Polish):** Tạo `main.py` (dùng `asyncio`), ghép HUD, nhạc nền `bgm.ogg`, Screen Shake cho Ultimate và màn hình `GAME_OVER`.