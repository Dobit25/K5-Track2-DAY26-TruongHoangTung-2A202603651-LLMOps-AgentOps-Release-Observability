# Báo cáo cá nhân · Day26 Release gate — TruongHoangTung-2A202603651

> Mọi nhận định dưới đây dẫn chứng trực tiếp từ các report JSON (`traced: true`), registry, audit log và trace Langfuse được sinh ra bằng MSSV `2A202603651` trên bộ dữ liệu deterministic của lab. Các ảnh chụp giao diện Langfuse và Pull Request GitHub Actions (được đánh dấu rõ) sẽ do học viên chụp bổ sung từ UI.

## 1. Thông tin

- Họ tên: Trương Hoàng Tùng
- MSSV (trùng `student.yaml`): `2A202603651`
- Email: 26ai.tungth2@vinuni.edu.vn
- Link repository: `https://github.com/Dobit25/K5-Track2-DAY26-TruongHoangTung-2A202603651-LLMOps-AgentOps-Release-Observability`
- Dataset version (in ra khi chạy `eval`): `ds-301027ec09` (bộ `main`, n=20) | `ds-d138266e16` (bộ `peak`, n=20)
- Hệ điều hành / Python: Windows / Python `3.13.9` (`.venv`)

## 2. CP1 — Trace agent ADK

- Code `TODO 2` → `TODO 7` đã hoàn thiện trong `src/part1_adk_tracing.py`:
  - `TODO 2`: `GoogleADKInstrumentor().instrument()`
  - `TODO 3`: `hello_agent` với instruction yêu cầu luôn chào bằng tool `say_hello` và `tools=[say_hello]`
  - `TODO 4`: `trace_name="hello-agent-request"`, `tags=["google-adk", "cookbook"]`, `metadata={"example": "named-trace"}`
  - `TODO 5`: `researcher` dùng `output_key="research_notes"`, `writer` đọc `{research_notes}` trong instruction, `Workflow(name="research_pipeline", edges=[("START", researcher), (researcher, writer)])`
  - `TODO 6`: `predefined_trace_id = Langfuse.create_trace_id()`
  - `TODO 7`: `langfuse.create_score(trace_id=predefined_trace_id, name="user-feedback", value=1, data_type="NUMERIC", comment="The answer was helpful.")`
- Trace Example 1 (span tool), Example 2 (tên/tag/metadata), Example 3 (span từng agent), Example 4 (score):
  - Đã chạy thành công `python src/part1_adk_tracing.py` (dùng `GEMINI_MODEL=gemini-3.5-flash-lite` sau khi model mặc định chạm giới hạn 5 RPM ở free tier), log lưu tại `submission/evidence/cp1-adk-tracing.txt`.
  - **Example 4 (`adk-request`, có score `user-feedback = 1`):** `Scored trace_id = 17c88dab7bb9b172432e2ee134bea8df`.
  - Các trace Example 1, Example 2 (`hello-agent-request`), Example 3 (`research-pipeline`) đều đã gửi lên Langfuse Cloud theo `user_id = 2A202603651` *(bổ sung ảnh chụp từ giao diện Langfuse vào `submission/evidence/` nếu cần)*.
- Vì sao Example 2 phải dùng `run_async()`:
  - OpenTelemetry truyền trace context và các attribute từ `propagate_attributes(...)` qua Python `contextvars`. Hàm đồng bộ `runner.run()` tự tạo vòng lặp event loop / thread nội bộ ở mỗi bước nên không giữ nguyên ngữ cảnh `contextvars` từ `with propagate_attributes(...)` bên ngoài, khiến `trace_name`, `tags` và `metadata` bị rơi khỏi span. Dùng `await runner.run_async(...)` chạy trực tiếp trong cùng coroutine nên giữ nguyên OTel context cho mọi span con.

## 3. CP2 — Release unit và baseline

- Digest của v1: `sha256:417e8368e80dc27a` (đăng ký trong `release/registry.json`, nhãn `production -> v1`)
- Trường nào nằm trong digest, trường nào không, vì sao:
  - **Nằm trong digest (`PINNED_FIELDS`):** `model`, `params`, `prompt`, `tools`. Đây là các trường quyết định trực tiếp hành vi, độ chính xác, chi phí và latency của LLM; đổi bất kỳ giá trị nào trong các trường này phải tạo ra digest mới và version mới.
  - **Không nằm trong digest:** `name`, `description`, `commit_message` và các trường mô tả khác. Chúng chỉ phục vụ con người đọc/ghi chú, không làm thay đổi output của trợ lý nên không được làm đổi digest.
- Metric baseline v1 (report `submission/reports/eval-v1-417e8368.json`):
  - `n = 20`, `scored = 20`, `judge_coverage = 1.0` (100.0%)
  - `score = 0.7` (70.0%): `category_acc = 0.9` (90.0%), `priority_acc = 0.6` (60.0%), `escalate_acc = 0.6` (60.0%)
  - `json_valid_rate = 1.0` (100.0%), `tool_error_rate = 0.0` (0.0%)
  - `p95_latency_ms = 1082.3` ms (~1082 ms), `cost_per_item_usd = 0.000065` USD
- Field yếu nhất và 2 ví dụ minh họa (từ `submission/reports/eval-v1-417e8368.json`):
  - **Field yếu nhất:** `priority` (60.0%) và `escalate` (60.0%), thấp hơn nhiều so với `category` (90.0%).
  - **Ví dụ 1 — Ticket `T016` (`needs_lookup=true`, sai cả `priority` lẫn `escalate`):**
    - Output v1: `{"category": "sai_dia_chi", "priority": "P3", "escalate": true, "summary": "[sai_dia_chi/P3] Đơn LX304038 ghi sai số nhà..."}` (`correct`: `category=true`, `priority=false`, `escalate=false`).
    - Trace id Langfuse: `4e9787182dec6a6a36ed8459a8021724` (version `v1-417e8368`).
  - **Ví dụ 2 — Ticket `T033` (`needs_lookup=false`, sai cả `priority` lẫn `escalate`):**
    - Output v1: `{"category": "hang_hong", "priority": "P3", "escalate": false, "summary": "[hang_hong/P3] điện thoại trong đơn LX930265 bị ướt và hỏng mạch, trị giá 4.500.000 đ"}` (`correct`: `category=true`, `priority=false`, `escalate=false`). Hàng hỏng trị giá 4.500.000đ nhưng bị gán nhầm `P3` và `escalate=false`.
    - Trace id Langfuse: `1172730c6c90d23d3f8d7b6a3ea44fc8` (version `v1-417e8368`).
- Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:
  - Khi chạy `eval --label production` hoặc `ci`/`release`, hệ thống tính lại `compute_digest` của `release/bundles/v1.yaml` và đối chiếu với `digest` lưu trong `release/registry.json`. Nếu file bị sửa, digest sẽ lệch và CLI lập tức dừng với thông báo lỗi *"File ... đã bị sửa sau khi đăng ký... Version là bất biến"*.
  - Điều này là đúng vì mỗi version trong registry phải bất biến (immutable): nếu cho phép sửa tại chỗ, nhãn `production` không còn đảm bảo trỏ về đúng artifact đã được eval và rollback sẽ không khôi phục được cấu hình cũ.

## 4. CP3 — Eval gate

- Lần INCONCLUSIVE (log lưu tại `submission/evidence/gate-inconclusive.txt`):
  - Lệnh:
    - `python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --no-trace --out submission/reports/eval-v1-limit10.json`
    - `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10.json`
  - Kết quả: `GATE (gate-v1): INCONCLUSIVE` (exit code `2`)
  - Lý do: `candidate n=10 < min_samples=15` (chưa đủ số mẫu tối thiểu theo `release/policy.yaml`).
- Lần thử với bundle `scratch/v1-temp.yaml` (`temperature: 1.25`, log lưu tại `submission/evidence/gate-temp-experiment.txt`):
  - Lệnh:
    - `python src/run.py eval --bundle scratch/v1-temp.yaml --no-trace` (sinh `submission/reports/eval-v1-temp-aa56e54c.json`, `score = 51.7%` [cat 75.0%, pri 35.0%, esc 45.0%])
    - `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-aa56e54c.json`
  - Kết quả: `GATE (gate-v1): FAIL` (exit code `1`)
  - Các check:
    - Đạt: `json_valid_rate = 1.0000 >= 0.95`, `tool_error_rate = 0.0000 <= 0.05`, `p95_latency_ratio = 1.0000 <= 1.3`, `cost_ratio = 1.0000 <= 2.0`.
    - Hỏng: `score_drop = 0.1833` (`0.7 - 0.516667`) không thỏa `<= 0.02`.
- INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS:
  - `FAIL` nghĩa là đã có đủ bằng chứng thống kê (`n >= min_samples`, `judge_coverage >= min_judge_coverage`) và kết quả cho thấy candidate kém hơn ngưỡng cho phép ở ít nhất 1 check.
  - `INCONCLUSIVE` nghĩa là **thiếu bằng chứng** (mẫu quá ít hoặc judge chưa chấm đủ), nên không thể kết luận candidate tốt hay xấu. Nếu coi `INCONCLUSIVE` là `PASS`, chỉ cần hệ thống judge bị timeout hoặc chạy eval trên vài mẫu dễ là bundle lỗi có thể lọt thẳng lên production.
- Vì sao `score_drop` so với baseline:
  - Một ngưỡng tuyệt đối (ví dụ `score >= 0.75`) không bắt được trường hợp bundle đang chạy ở `0.90` bị tụt xuống `0.80` ("tụt vài điểm nhưng vẫn trên ngưỡng", slide §3). So sánh tương đối `baseline.score - candidate.score <= 0.02` đảm bảo mọi regression đáng kể so với production hiện tại đều bị chặn, bất kể mức điểm tuyệt đối đang cao hay thấp.

## 5. CP4 — Candidate và phát hành

- Bạn sửa gì trong `v2.yaml`, nhắm vào điểm yếu nào ở CP2:
  - Trong `release/bundles/v2.yaml` (`sha256:c649f1d099d2f675`), giữ nguyên `model: logix-mini`, `temperature: 0.2`, `max_tokens: 256` và schema tool `lookup_order(order_id)`, chỉ cải tiến `prompt`: bổ sung luật phân loại rõ ràng cho từng mức `P1`, `P2`, `P3`, quy tắc `escalate = true khi ...`, và ví dụ minh họa cụ thể. Thay đổi này nhắm trực tiếp vào điểm yếu `priority_acc = 60%` và `escalate_acc = 60%` phát hiện ở CP2.
- Metric v1 → v2 (từ `submission/reports/rel-cb5746a2f3-baseline.json` và `rel-cb5746a2f3-candidate.json`):

| Metric | v1 | v2 |
|---|---|---|
| score | 70.0% (`0.7000`) | 90.0% (`0.9000`) |
| category / priority / escalate | 90.0% / 60.0% / 60.0% | 95.0% / 85.0% / 90.0% |
| p95 latency | 1082.3 ms | 1119.3 ms |
| cost / item | $0.000065 | $0.000078 |

- Đánh đổi cost/latency so với giới hạn trong policy:
  - Do prompt dài hơn (thêm luật và ví dụ), input token tăng nhẹ nên `p95_latency` tăng từ `1082.3 ms` lên `1119.3 ms` (`p95_latency_ratio = 1.0342 <= 1.3`, tăng +3.42%) và `cost_per_item` tăng từ `$0.000065` lên `$0.000078` (`cost_ratio = 1.2000 <= 2.0`, tăng +20.0%). Cả hai vẫn nằm rất an toàn dưới trần policy (`1.3` và `2.0`), đổi lại `score` tăng +20 điểm phần trăm (`priority` +25%, `escalate` +30%).
- Release `paused` (judge-timeout) và `promoted`:
  - `paused`: `release_id = rel-360dc3b896` (`--judge-timeout 0.3` → `judge_coverage = 0.7 < 0.9` cho cả baseline và candidate → `INCONCLUSIVE` → `action = paused`, production giữ nguyên `v1`). Evidence: `submission/reports/rel-360dc3b896-baseline.json`, `rel-360dc3b896-candidate.json`, `rel-360dc3b896-gate.json`.
  - `promoted`: `release_id = rel-cb5746a2f3` (`judge_coverage = 1.0`, mọi check đạt → `PASS` → `action = promoted`, production chuyển sang `v2`). Evidence: `submission/reports/rel-cb5746a2f3-baseline.json`, `rel-cb5746a2f3-candidate.json`, `rel-cb5746a2f3-gate.json`.
- Link PR có check `eval-gate` xanh:
  - *[CHỜ BỔ SUNG SAU KHI TẠO PR TRÊN GITHUB]* (đính kèm ảnh check xanh trong `submission/evidence/`).
- So sánh v1 và v2 trên cùng ticket (ví dụ `T002` và `T016` từ report JSON & Langfuse):
  - Ticket `T002`: v1 (`trace_id = c22c8e17b3d2e78a160083e1872644ad`) dự đoán `priority = P3` (sai), v2 (`trace_id = 675e48904288bfab28fbb8f5a725bba2`) dự đoán `priority = P2` (đúng cả `category`, `priority`, `escalate`).
  - Ticket `T016`: v1 (`trace_id = 4e9787182dec6a6a36ed8459a8021724`) dự đoán `priority = P3`, `escalate = true` (sai cả 2), v2 (`trace_id = 0c1e02386e36d755d3414f4b2cd4c626`) dự đoán `priority = P2`, `escalate = false` (đúng cả 3 trường).

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (giờ UTC trong `release/audit_log.jsonl`, sự kiện, release id):
  1. `2026-12-12T16:17:38Z` (`rel-d2f16a031d`): Đồng nghiệp tạo hotfix `release/bundles/v3-hotfix.yaml` (`sha256:62e763dd1c51bbc5`) với commit *"Giảm chi phí output token theo yêu cầu tài chính"*. Chạy release gate → `FAIL` → **`blocked`**, production vẫn ở `v2`.
  2. `2026-12-12T16:17:43Z` (`rel-ef85199823`): Sales ép đẩy gấp → chạy release với `--override emergency-promotion-v1 --ticket INC-2601` → **`override-promoted`**, production lên `v3`.
  3. `2026-12-12T16:17:47Z` (`eval-main-d44c7b65`): Chạy `eval --label production` quan sát production `v3` → phát hiện regression toàn diện (`json_valid_rate = 0.0%`, `score = 0.0%`).
  4. `2026-12-12T16:17:49Z` (`rel-1b1d9ab770`): Thực hiện `rollback --to-version 2 --ticket INC-2601` → **`rolled-back`**, production lập tức quay lại `v2` (`sha256:c649f1d099d2f675`).
- **Thay đổi trong hotfix** (`diff` giữa `v2.yaml` và `v3-hotfix.yaml`):
  - Trường pinned khác nhau: `['params']`
  - `params`: từ `{"temperature": 0.2, "max_tokens": 256}` thành `{"temperature": 0.2, "max_tokens": 40}`.
- **Nguyên nhân gốc** và chuỗi bằng chứng:
  - **Trường bị đổi:** `params.max_tokens` bị giảm từ `256` xuống `40`.
  - **Biểu hiện trong output/trace (`submission/reports/eval-v3-hotfix-62e763dd.json`, `traced: true`):** 20/20 ticket đều có `finish_reason: "length"` và `json_valid: false`, chuỗi JSON bị cắt ngang trước khi đóng ngoặc `}`:
    - Ticket `T002` (`trace_id = e24441cf0bc155f49031f8eaf1be532d`, version `v3-62e763dd`): `"{\"category\": \"sai_dia_chi\", \"priority\": \"P2\", \"escalate\": false, \"summary\": \"[sai_dia_chi/P2] Đơn LX887507 ghi sai số nh"` (`finish_reason = "length"`, `json_valid = false`).
    - Ticket `T007` (`trace_id = b5e4a81084d675330c0c264ed100e48c`, version `v3-62e763dd`): `"{\"category\": \"hang_hong\", \"priority\": \"P2\", \"escalate\": true, \"summary\": \"[hang_hong/P2] Đơn LX614883: ghế văn phòng gia"` (`finish_reason = "length"`, `json_valid = false`).
  - **Check gate hỏng (`submission/reports/rel-d2f16a031d-gate.json`):**
    - `json_valid_rate = 0.0000` (ngưỡng `>= 0.95`) — **HỎNG**
    - `score_drop = 0.9000` (`0.9000 - 0.0000`, ngưỡng `<= 0.02`) — **HỎNG**
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không? (dẫn số):
  - **Có.** Vì `max_tokens = 40` cắt cụt mọi JSON output, làm `json_valid_rate` tụt xuống `0.0000` (thấp hơn rất nhiều so với ngưỡng tuyệt đối `json_valid_rate_min = 0.95`) và kéo `score` về `0.0000`. Tuy nhiên trong thực tế, những lỗi nhẹ hơn làm `score` tụt nhẹ mà không hỏng JSON (ví dụ temperature tăng làm score tụt từ `0.90` xuống `0.84`) sẽ lọt qua ngưỡng tuyệt đối nếu thiếu check tương đối `score_drop`.
- **Override:**
  - `name`: `emergency-promotion-v1`, `reason`: `"Sales yeu cau day hotfix gap trong dem de giam chi phi token"`, `ticket`: `INC-2601`.
  - Cách kiểm soát override: chỉ cho phép các tên override nằm trong whitelist `allowed_overrides` của policy; bắt buộc có `reason` và `ticket` hợp lệ (không rỗng) gắn với hệ thống incident; mọi lần override đều ghi vào audit log append-only để hậu kiểm, yêu cầu người thứ 2 phê duyệt (two-person rule) và có SLA tự động rollback nếu metric production vượt ngưỡng cảnh báo.
- **Rollback:**
  - Lệnh: `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2601`
  - Thời gian thực hiện: tức thì (< 1 giây), chỉ cần `registry.json` đã lưu sẵn bất biến `v2` (`sha256:c649f1d099d2f675`) và dời nhãn `production` từ `3` về `2` mà không cần chạy lại eval hay build/deploy lại code.
- **Phòng ngừa:**
  - Thêm check tối thiểu cho `params.max_tokens` (hoặc cảnh báo sớm khi `finish_reason == "length"` > 0%) vào policy/CI; không cho phép dùng override cho lỗi hỏng cấu trúc (`json_valid_rate = 0%`); gắn cảnh báo tự động rollback khi production `json_valid_rate` tụt dưới 95%.
- Link PR có check `eval-gate` đỏ:
  - *[CHỜ BỔ SUNG SAU KHI PUSH NHÁNH `v3-hotfix.yaml` & TẠO PR TRÊN GITHUB]* (đính kèm ảnh check đỏ trong `submission/evidence/`).

## 7. Bonus

- **B1 — Canary (`src/lab/canary.py`, `tests/test_my_canary.py`):**
  - Đã cài `StickyRouter.assign` và `StickyRouter.abort`.
  - 3 test tự viết trong `tests/test_my_canary.py` kiểm tra:
    1. `test_sticky_assignment_when_percent_increases`: session đã gán `"stable"` ở mức 5% (dù có bucket nằm trong khoảng 10–19) vẫn giữ nguyên `"stable"` khi tăng tỉ lệ canary lên 25% rồi 50%, trong khi session mới có bucket 10–19 sẽ vào `"canary"`.
    2. `test_abort_keeps_existing_canary_and_routes_new_to_stable`: khi `abort()`, `aborted=True`, `canary_percent=0`, trả về danh sách session canary đang mở được sắp xếp tăng dần để drain, session đang mở vẫn giữ cohort cũ, còn session mới luôn đi `"stable"`.
    3. `test_end_session_releases_assignment`: gọi `end_session()` giải phóng assignment để session mở lại sau đó nhận theo tỉ lệ hiện tại.
  - Vì sao hash ổn định theo `session_id` vẫn chưa đủ: nếu chỉ tính `bucket(session_id) < canary_percent` ở mỗi lượt mà không lưu lại assignment của session, một session có `bucket = 15` sẽ đi `stable` ở lượt 1 (khi `canary_percent = 5`), rồi đột ngột bị chuyển sang `canary` ở lượt 2 (khi tăng `canary_percent = 25`), làm đổi model/prompt/tool giữa chừng một cuộc hội thoại đang mở.
- **B2 — Drift (`src/lab/drift.py`, log `submission/evidence/drift.txt`, report `submission/reports/eval-v2-peak.json`):**
  - Kết quả `python src/run.py drift`:
    - `giao_tre`: `25.0%` (main) → `57.5%` (cao điểm)
    - `hang_hong`: `35.0%` → `5.0%`
    - `sai_dia_chi`: `35.0%` → `17.5%`
    - `hoan_tien`: `5.0%` → `10.0%`
    - `khac`: `0.0%` → `10.0%`
    - **`PSI = 1.7005 -> drift`** (vượt xa ngưỡng 0.2).
  - Metric production (`v2`) trên dữ liệu mùa cao điểm (`eval-v2-peak.json`, `ds-d138266e16`):
    - `score` giữ nguyên `90.0%`, nhưng cơ cấu từng field dịch chuyển rõ: `category_acc` giảm từ `95.0%` xuống `90.0%`, `escalate_acc` giảm từ `90.0%` xuống `85.0%`, `json_valid_rate` giảm từ `100.0%` xuống `95.0%`, trong khi `priority_acc` tăng từ `85.0%` lên `95.0%`.
  - Đề xuất ngưỡng cảnh báo tránh báo động giả: kết hợp ngưỡng PSI (`0.1 <= PSI <= 0.2` ở mức `watch`, `PSI > 0.2` ở mức `drift`) với **cửa sổ thời gian / cỡ mẫu tối thiểu** (ví dụ tính trên sliding window >= 200 ticket hoặc liên tiếp 2–3 khung giờ) và chỉ bắn pager alert khi drift đi kèm tụt metric chất lượng thực tế hoặc tỉ lệ `json_valid` / `tool_error` bất thường.

## 8. Khó khăn và cách xử lý

- **Khó khăn gặp phải:**
  1. Khi chạy CP1 với model mặc định (`gemini-3.5-flash` / `gemini-3.6-flash`), Google Gemini Free Tier trả về lỗi `429 RESOURCE_EXHAUSTED` (giới hạn 5 requests/phút) tại Example 4; khi thử `gemini-2.5-flash-lite` thì gặp `404 NOT_FOUND` do model không còn mở cho tài khoản mới. Đổi sang `gemini-3.5-flash-lite` trong `.env` thì toàn bộ 4 ví dụ CP1 chạy thành công và gửi đủ trace + score lên Langfuse.
  2. Trên Langfuse khi cấu hình `.env`, nếu copy nguyên cả tên biến vào sau dấu `=` sẽ gặp lỗi `401 Unauthorized`; cần đảm bảo giá trị sau `=` chỉ chứa đúng `pk-lf-...` và `sk-lf-...`.

## 9. Tự đánh giá

- Điểm tự chấm theo `RUBRIC.md`:
  - **C1 (CP1):** `9–10/10` (TODO 2–7 chạy hoàn chỉnh với `Scored trace_id = 17c88dab7bb9b172432e2ee134bea8df`, giải thích đúng `run_async`; bổ sung thêm 4 ảnh chụp từ Langfuse UI nếu cần).
  - **C2 (CP2):** `15/15` (pass test digest, `registry.json` và report v1 có `traced: true`, đủ `trace_id` cho 2 ví dụ minh họa `T016`, `T033`).
  - **C3 (CP3):** `25/25` (pass test gate, đủ 2 log `gate-inconclusive.txt` và `gate-temp-experiment.txt`, giải thích đầy đủ).
  - **C4 (CP4):** `17–20/20` (`decide_and_record` pass test, `v2.yaml` PASS gate tăng score 70% → 90%, audit có `paused` + `promoted`, có `trace_id` so sánh v1/v2; cần mở PR lấy ảnh check xanh để đạt đủ 20/20).
  - **C5 (CP5):** `17–20/20` (đúng lỗi `max_tokens=40` theo MSSV, audit đủ `blocked`, `override-promoted`, `rolled-back`, có `trace_id` v3 minh họa; cần mở PR lấy ảnh check đỏ để đạt đủ 20/20).
  - **C6 (Báo cáo & nộp bài):** `9–10/10` (đúng tên file báo cáo, không lộ key, commit & push đầy đủ JSON).
  - **Bonus B1 & B2:** `10/10` (`canary.py` + 3 test trong `tests/test_my_canary.py`, `drift.py` + log PSI + eval peak).
- Điều học được nhiều nhất: hiểu rõ sự khác biệt giữa `FAIL` và `INCONCLUSIVE` trong eval gate, tầm quan trọng của release bundle có digest bất biến và nhãn `production` di động giúp rollback trong tích tắc mà không cần deploy lại code.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: `README.md`, `CHECKPOINTS.md`, `RULES.md`, `RUBRIC.md`, `SUBMISSION.md` trong repository Day26; Langfuse & Google ADK documentation.
- Công cụ AI đã dùng: Trợ lý lập trình AI (Antigravity / Gemini) hỗ trợ kiểm tra API `google-adk` / `langfuse`, cài đặt các hàm TODO (`compute_digest`, `decide`, `decide_and_record`, `StickyRouter`, `psi`, `part1_adk_tracing.py`), chạy kiểm thử CLI và tổng hợp số liệu từ JSON report vào báo cáo.
