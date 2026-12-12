# Đồng Hành — Hệ trợ giúp quyết định cho quỹ từ thiện

Ứng dụng bài tập lớn nhóm 6, môn IT4341. Hỗ trợ xếp hạng hồ sơ hộ gia đình trong từng đợt hỗ trợ. Hội đồng xem căn cứ đánh giá và quyết định hồ sơ được duyệt; hệ thống lưu riêng các lần bàn giao thực tế.

## Công nghệ

- Frontend: HTML, CSS, JavaScript ES modules, không cần bước build.
- Backend: Python, FastAPI, Pydantic.
- Lưu trữ: SQLite và SQLAlchemy.
- Phương pháp: chọn TOPSIS hoặc tổng điểm có trọng số để xếp hạng; AHP là lựa chọn phụ để xác định trọng số.

## Chạy ứng dụng

Yêu cầu Python 3.10 trở lên. Mở PowerShell tại thư mục dự án:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Nếu đã cài môi trường, chỉ cần lệnh cuối, hoặc chạy `./start.ps1`.

- Giao diện: http://127.0.0.1:8000/
- Tài liệu API: http://127.0.0.1:8000/docs
- Kiểm tra dịch vụ: http://127.0.0.1:8000/api/health

Cơ sở dữ liệu được tạo tại `backend/charity.db`. Đặt biến môi trường `CHARITY_DATABASE_URL` nếu muốn dùng một cơ sở dữ liệu khác. Dữ liệu được giữ lại sau khi tắt ứng dụng.

## Dùng thử

Lần đầu mở, ứng dụng chưa có dữ liệu. Bấm **Nạp dữ liệu minh họa** ở trang Tổng quan để tạo 32 hộ giả lập, 3 sự kiện, 6 đợt và lịch sử hỗ trợ. Nút này chỉ hoạt động khi cơ sở dữ liệu trống, không ghi đè dữ liệu đang có. Dữ liệu minh họa phục vụ trình diễn, không phải hồ sơ thực hoặc dữ liệu đã khảo sát.

Quy trình làm việc:

1. Tạo sự kiện/chương trình, chọn loại: thiên tai, dịch bệnh hoặc khó khăn thường xuyên.
2. Tạo đợt thuộc sự kiện đó; chọn ngày đánh giá, số hồ sơ đề xuất K và phạm vi địa bàn.
3. Thêm hồ sơ từ hộ đã có hoặc tạo hộ mới. Nhập hoàn cảnh tại thời điểm đợt, nhu cầu và thuộc tính riêng theo loại hỗ trợ.
4. Xác minh hồ sơ và lịch sử. Hồ sơ chưa xác minh được giữ lại trong danh sách chờ, không tự thay thông tin chưa biết bằng 0 để tính điểm.
5. Thiết lập trọng số và các ngưỡng quy đổi; có thể dùng AHP và kiểm tra tỷ số nhất quán CR.
6. Xếp hạng; xem điểm, thứ hạng đối chiếu, chi tiết từng thuộc tính và danh sách đề xuất. Xuất bảng CSV nếu cần.
7. Hội đồng ghi quyết định xét duyệt. Khi bàn giao xong, thêm bản ghi thực nhận tại **Lịch sử hỗ trợ**.

Đơn vị tiền nhập trong hồ sơ là **đồng (VND)**. Nếu giới hạn địa bàn, nhập các địa bàn cách nhau bằng dấu `;`, khớp tên địa bàn của hộ; để trống để xét mọi hồ sơ của đợt.

## Mô hình dữ liệu và tính điểm

Quan hệ chính: loại hỗ trợ M → sự kiện X → các đợt hỗ trợ. Một hộ có một hồ sơ trong mỗi đợt. Hồ sơ lưu hoàn cảnh theo từng đợt; thay đổi hồ sơ đợt sau không sửa hoàn cảnh đã lưu của đợt trước.

Sáu thuộc tính chung:

| Thuộc tính | Cách tính | Chiều ưu tiên |
| --- | --- | --- |
| Thu nhập bình quân | Tổng thu nhập tháng hiện tại / số thành viên hiện tại | Thấp |
| Tỷ lệ phụ thuộc | Số người phụ thuộc / số thành viên hiện tại | Cao |
| Thiếu hụt nhu cầu | Trung bình `max(0, 1 - mức hiện có / mức cần)` của các nhóm nhu cầu | Cao |
| Cấp thiết | `1 - min(max(0, số ngày đến hạn cần hỗ trợ) / Tu, 1)` | Cao |
| Nguồn dự phòng | `min(dự phòng khả dụng / (chi thiết yếu tháng × Tr), 1)` | Thấp |
| Khoảng cách nhận hỗ trợ | Chưa từng nhận trong cùng sự kiện: 1; đã nhận: `min(số ngày từ lần gần nhất / Ta, 1)` | Cao |

Mức hiện có và mức cần trong mỗi nhóm nhu cầu phải cùng đơn vị và cùng khoảng thời gian. Hạn cần hỗ trợ là dữ liệu được cán bộ xác minh. Các ngưỡng mặc định chỉ phục vụ minh họa: Tu = 30 ngày, Tr = 3 tháng, Ta = 30 ngày; người ra quyết định có thể thay đổi theo đợt.

Thiên tai có thêm tỷ lệ thiệt hại tài sản thiết yếu và tỷ lệ thành viên bị thương/tử vong. Hai nhóm bị thương và tử vong được nhập tách biệt. Dịch bệnh có thêm tỷ lệ thành viên bị ảnh hưởng và mức gián đoạn sinh kế `min(số ngày gián đoạn / Tj, 1)`, với Tj mặc định 30 ngày. Khó khăn thường xuyên dùng sáu thuộc tính chung.

Lịch sử lấy lần **thực nhận gần nhất trong đúng sự kiện X**, tính đến ngày đánh giá, kể cả nhận từ đợt trước của sự kiện đó. Bản ghi mới được duyệt, lần nhận của sự kiện khác và lần nhận sau ngày đánh giá không làm thay đổi điểm lịch sử. Chưa xác minh lịch sử được phân biệt với đã xác minh là chưa từng nhận.

Trong trang đợt hỗ trợ, chọn **Phương pháp xếp hạng** rồi bấm **Tính xếp hạng**. Thứ tự và nhóm K theo phương pháp đã chọn; phương pháp còn lại dùng để đối chiếu. Mỗi lần tính lưu riêng phương pháp và kết quả, bao gồm khi xuất CSV.

TOPSIS chuẩn hóa vector, nhân trọng số, tìm nghiệm lý tưởng theo chiều cao/thấp của mỗi tiêu chí, rồi tính `s = d- / (d+ + d-)`. Tổng điểm có trọng số dùng chuẩn hóa min–max theo chiều ưu tiên. Trọng số phải không âm và có ít nhất một giá trị dương; hệ thống tự chuẩn hóa tổng về 1. Đây là mô hình tính trực tiếp từ hồ sơ và thiết lập của người ra quyết định, không có bước huấn luyện.

Nếu các hồ sơ không phân biệt được trên các tiêu chí có trọng số, quy ước TOPSIS = 0,5 và hiển thị cảnh báo đồng hạng. Nếu đồng điểm tại vị trí K, danh sách giữ cả nhóm đồng điểm để hội đồng xem xét.

Mỗi lần đánh giá lưu bản chụp đầu vào, trọng số, tham số và kết quả. Sửa dữ liệu liên quan sẽ đánh dấu kết quả cũ cần tính lại; kết quả đã lưu vẫn xem được. Thay đổi quyết định duyệt không tự sửa dữ liệu tính điểm hoặc tạo lịch sử thực nhận.

## Cấu trúc

```text
backend/
  app/
    main.py       # API, kiểm tra nghiệp vụ, phục vụ frontend
    models.py     # Sự kiện, đợt, hộ, hồ sơ, lịch sử, lần đánh giá
    schemas.py    # Kiểm tra dữ liệu nhập
    catalog.py    # Bộ tiêu chí, ngưỡng và trọng số mặc định
    ranking.py    # Công thức thuộc tính, TOPSIS, tổng điểm
    services.py   # Lịch sử cùng sự kiện, điều kiện và bản chụp đầu vào
    demo.py       # Dữ liệu giả lập, chỉ tạo khi được yêu cầu
    database.py   # Kết nối SQLite
  tests/
    test_app.py
    browser_smoke.py
frontend/
  index.html
  css/style.css
  js/
    core.js
    views.js
    forms.js
    main.js
start.ps1
```

## Kiểm tra

Kiểm tra công thức và API bằng cơ sở dữ liệu trong bộ nhớ:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s backend/tests -v
```

Kiểm tra giao diện với Playwright và Chrome trên Windows:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -X utf8 backend/tests/browser_smoke.py
```

Bộ kiểm tra trình duyệt dùng Chrome tại `C:/Program Files/Google/Chrome/Application/chrome.exe`; có thể đổi đường dẫn trong script. Script tạo cơ sở dữ liệu tạm riêng, tự dừng máy chủ kiểm thử và lưu ảnh giao diện tại `docs/preview/`.

Ứng dụng hiện phục vụ chạy cục bộ và trình diễn học phần. Chưa có tài khoản, phân quyền hay quy trình triển khai công khai. Trọng số và ngưỡng minh họa cần được hội đồng xác định trước khi áp dụng cho hồ sơ thực.
"# IT4341---Tr-gi-p-qu-t-thi-n-l-a-ch-n-i-t-ng-nh-n-h-tr-" 
