import random
import copy

# Cấu hình chung
days = ["T2", "T3", "T4", "T5", "T6", "T7"]   # Các ngày học (Thứ 2 -> Thứ 7)
cas = ["Ca 1", "Ca 2", "Ca 3", "Ca 4"]        # Các ca học (mỗi ngày 4 ca)
SLOTS_PER_WEEK = len(days) * len(cas)         # Tổng số slot trong tuần (6 ngày * 4 ca = 24)
ROOMS = [f"P{i:03d}" for i in range(1, 31)]   # Danh sách 30 phòng học (P001, P002, …, P030)

MAX_TRIES = 2000                              # Số lần thử tối đa khi xếp lịch

# Hàm Kiểm tra slot hợp lệ
def valid_slot(slot, ses, schedule):
    for s in schedule.get(slot, []):
        if (
            s["room"] == ses["room"]       # trùng phòng
            or s["teacher"] == ses["teacher"] # trùng giảng viên
            or s["class"] == ses["class"]     # trùng lớp
        ):
            return False
    return True

# Hàm Mở rộng buổi học
def expand_sessions(sessions):
    expanded = []
    for cls, subj, teacher, count in sessions:   # lặp lại đúng số buổi cần mở
        expanded.append({
            "class": cls,                        # tên lớp học
            "subject": subj,                     # tên môn học
            "teacher": teacher,                  # tên giảng viên
            "room": random.choice(ROOMS),        # chọn ngẫu nhiên một phòng từ danh sách ROOMS
            "name": f"{cls}-{subj} ({i+1}) - {teacher}"  # in, tạo chuỗi mô tả dễ đọc. VD: CNTT-Toán (1) - A
        })
    return expanded

# Sinh lịch ngẫu nhiên
def random_schedule(sessions):
    expanded = expand_sessions(sessions)   # Lấy danh sách tất cả các buổi học (mỗi môn có nhiều buổi)
    schedule = {(d, c): [] for d in days for c in cas} # khởi tạo TKB rỗng (ma trận 2 chiều hàng cas, cột days)

    for ses in expanded: # duyệt từng buổi học
        placed = False
        for _ in range(MAX_TRIES):  # thử tối đa 2000 lần
            slot = (random.choice(days), random.choice(cas))  # chọn slot ngẫu nhiên
            if valid_slot(slot, ses, schedule):   # hợp lệ
                schedule[slot].append(ses)  # gán buổi học vào slot
                placed = True
                break
        if not placed:
            raise ValueError(
                f"Không thể xếp session '{ses['name']}' vào slot hợp lệ."
            )
    return schedule

# Đánh giá lịch
def evaluate(schedule):
    score = 0
    day_count = {d: 0 for d in days}  # số buổi/ ngày
    ca_count = {c: 0 for c in cas}    # số buổi/ ca
    teacher_slots = {}                # lưu slot của từng GV

    for (d, c), lst in schedule.items():
        day_count[d] += len(lst)   # cộng số buổi vào ngày d
        ca_count[c] += len(lst)    # cộng số buổi vào ca c
        for ses in lst:
            teacher_slots.setdefault(ses["teacher"], []).append((d, c))

    for d in days:
        # Điểm +10 nếu ngày có học, -10 nếu ngày trống
        if day_count[d] > 0: score += 10 
        else: score -= 10
        # Phạt nếu một ngày > 4 buổi
        if day_count[d] > 4: score -= (day_count[d] - 4) * 5
        # Nếu ngày full tất cả các ca thì phạt
        if day_count[d] == len(cas): score -= 8

    avg = sum(ca_count.values()) / len(cas)
    variance = sum((c - avg) ** 2 for c in ca_count.values())
    score -= variance * 0.5

    ca_index = {c: i for i, c in enumerate(cas)}
    for teacher, slots in teacher_slots.items():
        slots_by_day = {}
        for d, c in slots:
            slots_by_day.setdefault(d, []).append(ca_index[c])
        for d, idxs in slots_by_day.items():
            idxs.sort() 
            # Nếu 3 ca liên tiếp dính liền thì phạt
            for i in range(len(idxs) - 2):
                if idxs[i+2] - idxs[i] == 2 and idxs[i+1] - idxs[i] == 1:
                    score -= 10

            # Nếu không có ca nào liền kề thì cộng điểm
            has_consecutive = any(idxs[i+1] - idxs[i] == 1 for i in range(len(idxs) - 1))
            if not has_consecutive:
                score += 5
    return score

# Xây dựng một mapping (bản đồ tra cứu) từ tên buổi học (session) đến slot (ngày, ca) mà nó được xếp
def build_ses_to_slot(schedule):
    m = {}
    for slot, lst in schedule.items():
        for ses in lst:
            m[ses["name"]] = slot
    return m

# Sinh neighbor
def neighbor(schedule, sessions):
    expanded = expand_sessions(sessions) # Lấy danh sách tất cả các buổi học (mỗi môn có nhiều buổi)
    new_schedule = {slot: list(lst) for slot, lst in schedule.items()} #Copy lại lịch hiện tại (schedule) thành new_schedule để không làm thay đổi lịch gốc
    ses_to_slot = build_ses_to_slot(new_schedule) # Tạo map: buổi học → slot (ngày, ca) để tra cứu nhanh buổi học đang ở đâu

    ses = random.choice(expanded) # Chọn ngẫu nhiên một buổi học
    old_slot = ses_to_slot.get(ses["name"]) # Lấy slot hiện tại của buổi học này. Nếu không tìm thấy thì trả về lịch cũ (không thay đổi)
    if old_slot is None:
        return new_schedule
    # Xóa buổi học khỏi slot cũ
    new_schedule[old_slot] = [s for s in new_schedule[old_slot] if s["name"] != ses["name"]]
    
    # Thử chèn lại buổi học vào slot mới
    placed = False
    for _ in range(MAX_TRIES):
        slot = (random.choice(days), random.choice(cas))
        if valid_slot(slot, ses, new_schedule):
            new_schedule[slot].append(ses)
            placed = True
            break
    
    # Nếu sau MAX_TRIES vẫn chưa đặt được → đặt lại vào chỗ cũ
    if not placed:
        new_schedule[old_slot].append(ses)
    
    return new_schedule

# Hill Climbing
def hill_climbing(sessions, iterations=1000):
    # 1. Tạo lịch ngẫu nhiên ban đầu
    current = random_schedule(sessions)
    current_score = evaluate(current)
    # 2. Lưu lại lịch tốt nhất (best) khởi đầu = current
    best = copy.deepcopy(current)
    best_score = current_score
    
    # 3. Lặp trong số lần cho phép (iterations)
    for _ in range(iterations):
        # Sinh một "neighbor" (lịch hàng xóm) từ current
        nxt = neighbor(current, sessions)
        nxt_score = evaluate(nxt)

        # Nếu neighbor tốt hơn hoặc bằng thì dịch chuyển sang neighbor
        if nxt_score >= current_score:
            current, current_score = nxt, nxt_score
        
        # Nếu neighbor này còn tốt hơn best từ trước tới giờ thì cập nhật best
        if current_score > best_score:
            best, best_score = copy.deepcopy(current), current_score

    # 4. Trả về lịch tốt nhất tìm được
    return best

def random_restart_hill_climbing(sessions, restarts=10, iterations=1000):
    best_overall, best_score = None, None

    # 1. Chạy hill climbing nhiều lần (restarts lần), mỗi lần random lịch khác nhau
    for _ in range(restarts):
        candidate = hill_climbing(sessions, iterations)   # chạy hill climbing 1 lần
        score = evaluate(candidate)                       # chấm điểm lịch tìm được

        # 2. Nếu đây là lịch tốt nhất từ trước tới giờ → cập nhật best_overall
        if best_overall is None or score > best_score:
            best_overall, best_score = candidate, score

    # 3. Trả về lịch tốt nhất trong tất cả các lần chạy
    return best_overall, best_score
