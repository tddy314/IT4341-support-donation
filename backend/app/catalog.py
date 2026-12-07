KINDS = {
    "disaster": {"label": "Thiên tai", "short": "Thiên tai", "description": "Thiệt hại, nơi ở và sinh kế sau thiên tai."},
    "epidemic": {"label": "Dịch bệnh", "short": "Dịch bệnh", "description": "Ảnh hưởng sức khỏe và gián đoạn sinh kế."},
    "hardship": {"label": "Khó khăn thường xuyên", "short": "Sinh hoạt", "description": "Hoàn cảnh kinh tế và nhu cầu sinh hoạt thiết yếu."},
}

COMMON = [
    {"key": "income", "symbol": "h", "label": "Thu nhập bình quân", "direction": "cost", "unit": "đ/người/tháng",
     "formula": "I / p", "help": "Tổng thu nhập hiện tại trong tháng chia số thành viên. Thấp hơn được ưu tiên."},
    {"key": "dependency", "symbol": "v", "label": "Người phụ thuộc", "direction": "benefit", "unit": "%",
     "formula": "d / p", "help": "Tỷ lệ thành viên phụ thuộc đã xác minh."},
    {"key": "deprivation", "symbol": "l", "label": "Thiếu hụt thiết yếu", "direction": "benefit", "unit": "%",
     "formula": "Trung bình max(0, 1 − lượng bảo đảm / lượng cần)",
     "help": "Các lượng phải cùng đơn vị và cùng giai đoạn đánh giá. Các nhóm nhu cầu được tính trọng số bằng nhau."},
    {"key": "urgency", "symbol": "u", "label": "Tính cấp thiết", "direction": "benefit", "unit": "%",
     "formula": "1 − min(số ngày còn chờ / Tu, 1)", "help": "Ngày cần hỗ trợ được xác minh; quá hạn được tính mức cấp thiết 1."},
    {"key": "reserve", "symbol": "r", "label": "Khả năng tự trang trải", "direction": "cost", "unit": "%",
     "formula": "min(F / (C × Tr), 1)", "help": "Nguồn dự phòng sử dụng được chia chi phí thiết yếu trong Tr tháng. Thấp hơn được ưu tiên."},
    {"key": "history", "symbol": "a", "label": "Khoảng cách lần nhận", "direction": "benefit", "unit": "%",
     "formula": "Chưa nhận: 1; đã nhận: min(số ngày từ lần nhận gần nhất / Ta, 1)",
     "help": "Chỉ thực nhận trong cùng sự kiện, đến ngày đánh giá. Đã duyệt chưa nhận không được tính."},
]
EXTRA = {
    "disaster": [
        {"key": "damage", "symbol": "z", "label": "Thiệt hại tài sản", "direction": "benefit", "unit": "%",
         "formula": "Thiệt hại / tài sản thiết yếu trước sự kiện", "help": "Không có tài sản thiết yếu (cả hai giá trị bằng 0): quy ước 0. Dữ liệu chưa biết không được điền 0."},
        {"key": "human_impact", "symbol": "b", "label": "Ảnh hưởng thành viên", "direction": "benefit", "unit": "%",
         "formula": "(Số người bị thương + tử vong) / số thành viên trước sự kiện",
         "help": "Hai nhóm không đếm trùng. Đây là tỷ lệ thành viên chịu ảnh hưởng, không phải thang đo mức độ thương tích."},
    ],
    "epidemic": [
        {"key": "illness", "symbol": "c", "label": "Thành viên bị ảnh hưởng", "direction": "benefit", "unit": "%",
         "formula": "Số thành viên bị ảnh hưởng / số thành viên trước sự kiện",
         "help": "Dựa trên thông tin đã xác minh trong cùng sự kiện dịch bệnh."},
        {"key": "interruption", "symbol": "j", "label": "Gián đoạn sinh kế", "direction": "benefit", "unit": "%",
         "formula": "min(số ngày gián đoạn / Tj, 1)", "help": "Số ngày nguồn sinh kế chính bị gián đoạn do sự kiện."},
    ],
    "hardship": [],
}
DEFAULT_CONFIG = {"urgency_days": 30, "reserve_months": 3, "history_days": 30, "interruption_days": 30}


def criteria_for(kind):
    return COMMON + EXTRA[kind]


def default_weights(kind):
    # Starting presets, explicitly presented as illustrative and editable.
    weights = {"income": 20, "dependency": 10, "deprivation": 20, "urgency": 20, "reserve": 15, "history": 15}
    if kind != "hardship":
        weights = {"income": 12, "dependency": 8, "deprivation": 16, "urgency": 18, "reserve": 12, "history": 10}
        weights.update({item["key"]: 12 for item in EXTRA[kind]})
    return weights
