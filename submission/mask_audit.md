# Mask audit · A-0002 · decision 3/4

Người dùng: Lo lx-0260 bi tre, doi sang xe khac phu hop giup toi.

## Phần được tính loss (37 / 1194 token)

```text
<tool_call>
{"name": "assign_vehicle", "arguments": {"shipment_id": "LX-0260", "vehicle_id": "XL-89"}}
</tool_call><|im_end|>
```

## Phần bị loại khỏi loss (trích)

```text
"customer_id": "C-002", "origin_hub": "CT1", "dest_city": "Cần Thơ", "status": "in_transit", "cold_chain": 0, "weight_kg": 1800, "promised_date": "2027-03-13", "vehicle_id": "XL-90"}
</tool_response><|im_end|>
<|im_start|>assistant
<tool_call>
{"name": "find_vehicles", "arguments": {"hub": "CT1", "vehicle_type": "truck", "min_capacity_kg": 1800}}
</tool_call><|im_end|>
<|im_start|>user
<tool_response>
[{"vehicle_id": "XL-89", "type": "truck", "capacity_kg": 3000}, {"vehicle_id": "XL-87", "type": "truck", "capacity_kg": 5000}]
</tool_response><|im_end|>
<|im_start|>assistant
<think>

</think>


```

| Kiểm tra | Kết quả |
|---|---|
| Tool result có bị tính loss không | False |
| Prompt lúc inference là prefix của text training | True |
| Số token supervised theo mode | {'decision': 37, 'all-assistant': 106, 'everything': 1194} |
| Render cả trajectory: số lượt có prefix đúng | 1/4 |

## Nhận xét của bạn

- Mode `decision` chỉ tính loss trên quyết định cuối của dòng (37/1194 token, 3,1%): khối `<tool_call>…</tool_call><|im_end|>`. Tín hiệu học dồn vào đúng thứ cần học là quyết định gọi tool, không bị loãng bởi system prompt hay dữ liệu đã có sẵn trong ngữ cảnh.
- Kết quả tool (`<tool_response>`) không được tính loss vì nó không do model sinh ra mà do môi trường (database) trả về. Nếu tính vào, model sẽ học cách tự bịa kết quả tool thay vì gọi tool thật.
- Mode `everything` (1194/1194 token) sẽ bắt model học thuộc cả system prompt và kết quả tool, đúng điều cần tránh.
- Chat template của Qwen3 xoá khối `<think>` ở các lượt assistant cũ, nên nếu render cả trajectory một lần thì chỉ 1/4 lượt có prompt khớp với lúc chạy thật. Vì vậy mỗi quyết định được tách thành một dòng train, để prompt lúc inference luôn là prefix của text train (kiểm tra = True).
