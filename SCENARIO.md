# GAME SCENARIO & CONTENT: MINI WAR (CHIẾN TUYẾN CỔ ĐẠI)

## 1. Bối cảnh & Phe phái (Theme & Factions)
- **Tên game:** `MINI WAR: SIEGE OF THE VALLEY`
- **Bối cảnh:** Hai pháo đài đối đầu nhau qua một con đường đất độc đạo. Không có cốt truyện dài dòng; toàn bộ diễn biến tập trung vào nhịp độ đẩy lính, giữ tuyến và dồn sát thương phá nhà chính.
- **Phe Người chơi (Trái - Blue Kingdom):**
  - Tên hiển thị: `Vệ Binh Thành Xanh`
  - Phong cách: Kỷ luật, phòng thủ phản công.
- **Phe AI (Phải - Red Legion):**
  - Tên hiển thị: `Quân Đoàn Đỏ`
  - Phong cách: Hung hãn, áp đảo bằng số lượng và đợt tổng tấn công theo thời gian.

---

## 2. Kịch bản Đợt tấn công (AI Wave Progression)
Thay vì để AI thả lính ngẫu nhiên hoàn toàn, trận đấu được chia làm **4 giai đoạn theo thời gian** để tạo cảm giác leo thang kịch tính (Agent ánh xạ bảng này vào `systems/spawner.py`):

| Giai đoạn | Thời gian | Tần suất spawn AI | Tỷ lệ ra lính (`melee` / `ranger` / `tank`) | Thông báo Banner trên màn hình (hiện 2.5s) |
| :--- | :---: | :---: | :---: | :--- |
| **Phase 1: Thăm dò** | `00:00 – 00:30` | `4.0s / lính` | `80% / 20% / 0%` | `"TRẬN CHIẾN BẮT ĐẦU!"` |
| **Phase 2: Giao tranh** | `00:30 – 01:15` | `3.0s / lính` | `50% / 35% / 15%` | `"ĐỊCH TĂNG CƯỜNG CUNG THỦ & KHIÊN SẮT!"` |
| **Phase 3: Tổng tiến công** | `01:15 – 02:00` | `2.2s / lính` | `35% / 35% / 30%` | `"CẢNH BÁO: QUÂN ĐOÀN ĐỎ TỔNG TẤN CÔNG!"` |
| **Phase 4: Tử chiến (Sudden Death)** | `Sau 02:00` | `1.5s / lính` | `30% / 40% / 30%` | `"TỬ CHIẾN! TỐC ĐỘ SINH LÍNH TỐI ĐA!"` |

---

## 3. Sự kiện Đặc biệt trong trận (Dynamic Events)
Agent triển khai 3 trigger sự kiện sau để trận đấu có cao trào:
1. **Phản công tuyệt vọng (Enemy Last Stand):** Khi HP nhà chính phe AI tụt xuống dưới `30%` (lần đầu tiên), AI lập tức spawn miễn phí **1 Tank + 2 Ranger** cùng lúc và hiện banner: `"NHÀ ĐỊCH SẮP SẬP! CHÚNG ĐANG PHẢN CÔNG!"`.
2. **Báo động nguy hiểm (Player Danger):** Khi HP nhà chính phe Player tụt xuống dưới `30%`, viền màn hình chớp đỏ nhẹ (hoặc hiện chữ đỏ nhấp nháy góc trên): `"CẢNH BÁO: PHÁO ĐÀI SẮP THẤT THỦ!"`.
3. **Kích hoạt Ultimate (`Space` - Mưa Thiên Thạch):**
   - Hiện dòng chữ ngắn giữa màn hình (`1.0s`): `"MƯA THIÊN THẠCH!"`
   - Màn hình tối đi nhẹ (`alpha = 60`) trong `0.5s`, rung màn hình `0.3s`, thiên thạch rơi xuống gây `80` sát thương toàn bộ lính địch.

---

## 4. Toàn bộ Văn bản Giao diện (UI Copy)
Dùng đúng các chuỗi chữ sau cho các màn hình trong `main.py`:

### Màn hình `MENU`
- **Tiêu đề chính:** `MINI WAR`
- **Phụ đề:** `Phá hủy pháo đài địch để giành chiến thắng`
- **Hướng dẫn điều khiển (góc dưới):**
  - `[1] Kiếm sĩ (15G)  |  [2] Cung thủ (25G)  |  [3] Khiên sắt (40G)`
  - `[SPACE] Mưa Thiên Thạch (Hồi chiêu 20s)`
- **Nút bấm:** `BẮT ĐẦU (ENTER)`

### Màn hình `PLAYING` (HUD)
- **Tài nguyên:** `Vàng: {gold}` | `Thời gian: {mm:ss}`
- **Ô kỹ năng:** Hiển thị phím tắt (`1`, `2`, `3`, `SPACE`), giá vàng, và số giây cooldown còn lại nếu đang hồi chiêu.

### Màn hình `GAME_OVER`
- **Nếu Player Thắng:**
  - Tiêu đề (Vàng/Xanh): `CHIẾN THẮNG!`
  - Thống kê: `Thời gian trận đấu: {mm:ss} | Lính địch đã diệt: {kills}`
  - Nút bấm: `CHƠI LẠI (R)` | `VỀ MENU (ESC)`
- **Nếu Player Thua:**
  - Tiêu đề (Đỏ): `THẤT BẠI!`
  - Thống kê: `Pháo đài đã thất thủ sau {mm:ss} | Lính địch đã diệt: {kills}`
  - Nút bấm: `THỬ LẠI (R)` | `VỀ MENU (ESC)`

---

## 5. Quy tắc Game Feel (Phản hồi thị giác)
- **Khi lính nhận sát thương:** Nhấp nháy trắng (`0.08s`) hoặc hiện số sát thương bay lên (`-15`, `-20`) rồi mờ dần.
- **Khi diệt lính địch:** Hiện chữ vàng nhỏ bay lên tại vị trí chết (`+7G`, `+12G`, `+20G`).
- **Âm thanh:** Nhạc nền `bgm.ogg` chạy xuyên suốt từ `MENU` sang `PLAYING`. Khi sang `GAME_OVER`, giảm âm lượng nhạc nền xuống `0.15`.