# LAB 21 · Báo cáo (1 trang)

Nhóm: Nguyễn Thành Nam (cá nhân) · Máy: Colab T4 (train + eval HF trên GPU; GGUF serve bằng llama.cpp trên CPU) · Adapter: live do tôi tự train
Đường: LogiX · Model: Qwen/Qwen3-0.6B
Repo: K5-L3B-Track3-Day21-NguyenThanhNam-2A202603934-LoRASFT · Thành viên và đóng góp: xem `TEAM.md`
Link adapter / GGUF: https://drive.google.com/drive/folders/1o50yMjqKh8-OpiXLVSWdkQnatw7dLoWw?usp=sharing (`adapters/n21-lora`, `n21-Q4_K_M.gguf`) · Công cụ AI đã dùng: Claude (Claude Code) để soạn notebook Colab, đọc lỗi và hỗ trợ viết báo cáo; mọi số liệu lấy từ `results/`

## 1 · Mask audit
Chỉ quyết định cuối của mỗi dòng mang loss: 37/1194 token (3,1%), đúng khối `<tool_call>…</tool_call><|im_end|>`. System prompt, lượt user và đặc biệt là kết quả tool (`<tool_response>`) chỉ là ngữ cảnh: kết quả tool do môi trường trả về chứ không do model sinh, tính loss vào sẽ dạy model tự bịa observation. Template Qwen3 xoá `<think>` ở lượt cũ nên render cả trajectory chỉ khớp prefix 1/4 lượt; vì vậy mỗi quyết định là một dòng train và prompt lúc inference luôn là prefix của text train.

## 2 · Train
Config: r=16, α=32, target all-linear, dropout 0.05, lr 2e-4, 1 epoch, effective batch 8, seed 21, fp16 · rows: 1040 (từ 1058 trajectory → 782 sau lọc verdict → 727 sau khử trùng; tách theo `task_id`, task dev không vào train) · 10,09 M tham số train (≈1,7% của 606 M) · thời gian: 11,3 phút (130 step).
Loss giảm từ 0,645 xuống < 0,01 từ khoảng step 30 và kết thúc 0,005. Loss thấp chỉ cho thấy model chép lại tốt các quyết định trong tập train, không nói gì về task dev chưa thấy (còn có thể là dấu hiệu học thuộc), nên không dùng loss để chọn hay kết luận; bước 3 mới trả lời.

## 3 · Base vs adapted trên cùng dev task / benchmark item IDs (k = 3)

| | prompt | pass^k | tokens / solved |
|---|---|---|---|
| base (prompt tốt nhất) | few | 0.27 | 13283 |
| adapted | zero | 0.95 | 3436 |
| regression: contract còn lại | base → adapted | 0.17 → 0.33 | |

(60 dev task mỗi contract, cùng task IDs, temperature 0.7. Base zero-shot đạt 0.07, nên baseline là few-shot. Regression đo trên contract B · SQL, cùng prompt few-shot.)

Kết luận: trên contract A (tool-call), adapter chỉ dùng prompt zero-shot đã thắng rõ prompt tốt nhất của base (0.95 vs 0.27 pass^3) và tốn ít hơn khoảng 4 lần token cho mỗi task giải được, vì prompt ngắn hơn (≈1054 vs 1920 token/call) và gần như không có lượt hỏng. Lỗi còn lại chủ yếu là quên đổi trạng thái xe (4 lượt). Contract B (SQL) không được train nhưng không bị regression, còn tăng 0.17 → 0.33, chủ yếu nhờ đúng format ```sql``` nhiều hơn (0.68 → 0.92); đây là quan sát trên 60 task, 1 seed, chưa đủ để khẳng định adapter làm SQL giỏi hơn.

## 4 · Export
| file | MB | pass^k |
|---|---|---|
| trước export (HF, cùng 30 task) | — | 0.97 |
| n21-f16.gguf | 1198.2 | 0.90 |
| n21-Q8_0.gguf | 639.4 | 0.90 |
| n21-Q4_K_M.gguf | 396.7 | 0.90 |

Sau export điểm giảm nhẹ 0.97 → 0.90 (29 → 27/30 task), nhưng f16, Q8_0 và Q4_K_M cho cùng điểm, nên lượng tử hoá không làm mất gì thêm (Q4 nhỏ hơn 3 lần). Phần chênh nhiều khả năng do đổi runtime (llama.cpp dùng chat template lưu trong GGUF, sampler khác HF) cộng nhiễu của 30 task. Template có nằm trong GGUF (4168 ký tự, `template_in_gguf: true`).

## 5 · Điều chúng tôi chưa chắc
- Chỉ một seed train và k = 3 ở temperature 0.7: các con số có nhiễu sampling. Ví dụ base zero-shot chạy lần đầu (batch 16, bị OOM ở mode few nên chạy lại) được 0.083, lần chạy lại (batch 4) được 0.067; báo cáo dùng lần chạy cuối, khớp `results/compare.json`.
- Dev chỉ 60 task mỗi contract, round-trip export chỉ 30 task: chênh 2–3 task là trong vùng nhiễu.
- Bước 3 chạy eval với `--batch 4` (không phải mặc định 16) để tránh OOM trên T4; không đổi task, k hay temperature.
- GGUF được serve bằng llama.cpp trên CPU (bản CUDA không nạp được trên Colab), chỉ ảnh hưởng tốc độ, không ảnh hưởng cách chấm.
- Mức tăng ở SQL chưa được giải thích chắc chắn; cần thêm seed và phân tích lỗi để biết là nhờ format hay nhờ logic.
