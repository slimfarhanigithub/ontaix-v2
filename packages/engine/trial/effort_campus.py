"""Independent campus references on authorized rows."""

from collections import Counter, defaultdict, deque
from datetime import date
from fractions import Fraction


def campus(courses: list[tuple], sessions: list[tuple]) -> list:
    course_info = {}
    campus_courses = defaultdict(list)
    for cid, launch, funding, site in courses:
        course_info[cid] = (date.fromisoformat(launch).toordinal(), funding, site)
        campus_courses[site].append(cid)

    by_course = defaultdict(list)
    by_studio = defaultdict(list)
    lab_attendance = Counter()
    fees = Counter()
    attendance = Counter()
    for sid, cid, day, fmt, count, fee, remarks, studio, _ in sorted(
        sessions, key=lambda row: (row[2], row[0])
    ):
        ordinal = date.fromisoformat(day).toordinal()
        by_course[cid].append((ordinal, sid, fmt, count, fee, remarks, studio))
        by_studio[studio].append((ordinal, cid, fee))
        if fmt == "L":
            lab_attendance[cid] += count
        group = (course_info[cid][2], fmt)
        fees[group] += fee
        attendance[group] += count

    launch_fees = run_total = review_loss = birch = 0
    for cid, rows in by_course.items():
        launch, funding, _ = course_info[cid]
        winners = {}
        studios = set()
        length = run_att = best_len = best_att = 0
        lab = peak = None
        for day, _sid, fmt, count, fee, remarks, studio in rows:
            # The first session on a date with a given attendance has the lowest ID.
            if day not in winners or count > winners[day][0]:
                winners[day] = (count, fee)
            studios.add(studio)

            if remarks is None:
                length += 1
                run_att += count
                if length > best_len:
                    best_len, best_att = length, run_att
            else:
                length = run_att = 0

            if fmt == "L":
                if peak is not None:
                    review_loss += max(0, lab - peak)
                lab, peak = count, None
            elif fmt == "R" and lab is not None:
                peak = count if peak is None else max(peak, count)

        run_total += best_att
        if peak is not None:
            review_loss += max(0, lab - peak)

        for day in sorted(winners, key=lambda d: (abs(d - launch), d))[:3]:
            fee = winners[day][1]
            launch_fees += fee if day >= launch else -fee

        if "Birch" in studios:
            share, extra = divmod(abs(funding), len(studios))
            if sorted(studios).index("Birch") < extra:
                share += 1
            birch += share if funding >= 0 else -share

    selected = 0
    for ids in campus_courses.values():
        ranked = sorted(ids, key=lambda i: (-lab_attendance[i], course_info[i][0], i))
        selected += sum(course_info[i][1] for i in ranked[: (len(ids) + 1) // 2])

    ranges = pairs = 0
    for rows in by_studio.values():
        daily = Counter()
        recent = deque()
        per_course = Counter()
        for day, cid, fee in rows:
            daily[day] += fee
            while recent and recent[0][0] < day - 14:
                _, old_cid = recent.popleft()
                per_course[old_cid] -= 1
            pairs += len(recent) - per_course[cid]
            recent.append((day, cid))
            per_course[cid] += 1

        balance = low = high = 0
        for day in sorted(daily):
            balance += daily[day]
            low = min(low, balance)
            high = max(high, balance)
        ranges += high - low

    rates = [Fraction(fees[g], n) for g, n in attendance.items() if n > 0]
    spread = int(max(rates) - min(rates)) if len(rates) >= 2 else 0
    return [
        launch_fees,
        selected,
        "west",
        ranges,
        pairs,
        "rent",
        run_total,
        spread,
        "enrollment",
        review_loss,
        birch,
    ]
