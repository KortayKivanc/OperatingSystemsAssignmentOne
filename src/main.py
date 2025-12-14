from dataclasses import dataclass


@dataclass
class Process:
    processId: str  # Örn: P001 str olarak al
    arrivalTime: int
    burstTime: int
    priority: int  # 0=high, 1=normal, 2=low


@dataclass
class Scheduler:
    waitingTime: float
    turnaroundTime: float
    finishTime: float
    startTime: float


def assignFileLines(path: str):
    processes = []
    priority_map = {"high": 0, "normal": 1, "low": 2}
    with open(path, "r") as file:
        header = file.readline()
        for line in file:
            line = line.strip()
            if not line:
                continue
            pid, arrival, burst, priority_str = line.split(",")
            arrival = int(arrival)
            burst = int(burst)
            priority = priority_map[priority_str.strip().lower()]

            process = Process(
                processId=pid.strip(),
                arrivalTime=arrival,
                burstTime=burst,
                priority=priority,
            )
            processes.append(process)

    return processes


def compute_metrics(processes, timeline):
    finish_times = {}
    for start, pid, end in timeline:
        if pid == "IDLE":
            continue
        finish_times[pid] = end

    waiting_times = {}
    turnaround_times = {}

    for p in processes:
        pid = p.processId
        finish = finish_times.get(pid, 0)
        turnaround = finish - p.arrivalTime
        waiting = turnaround - p.burstTime

        turnaround_times[pid] = turnaround
        waiting_times[pid] = waiting

    wt_values = list(waiting_times.values())
    tat_values = list(turnaround_times.values())

    max_waiting = max(wt_values) if wt_values else 0
    avg_waiting = sum(wt_values) / len(wt_values) if wt_values else 0

    max_turnaround = max(tat_values) if tat_values else 0
    avg_turnaround = sum(tat_values) / len(tat_values) if tat_values else 0

    throughputs = {}
    T_values = [50, 100, 150, 200]
    for T in T_values:
        count = sum(1 for pid, ft in finish_times.items() if ft <= T)
        throughputs[T] = count

    if not timeline:
        cpu_busy_time = 0
        total_time = 0
        context_switches = 0
    else:
        cpu_busy_time = sum(
            (end - start) for (start, pid, end) in timeline if pid != "IDLE"
        )
        total_time = timeline[-1][2]
        context_switches = 0
        prev_pid = timeline[0][1]
        for _, pid, _ in timeline[1:]:
            if pid != prev_pid:
                context_switches += 1
            prev_pid = pid

    context_switch_cost = 0.001
    effective_total_time = total_time + context_switches * context_switch_cost

    if effective_total_time > 0:
        cpu_efficiency = cpu_busy_time / effective_total_time
    else:
        cpu_efficiency = 0.0

    return {
        "waiting_times": waiting_times,
        "turnaround_times": turnaround_times,
        "max_waiting": max_waiting,
        "avg_waiting": avg_waiting,
        "max_turnaround": max_turnaround,
        "avg_turnaround": avg_turnaround,
        "throughputs": throughputs,
        "cpu_efficiency": cpu_efficiency,
        "context_switches": context_switches,
    }


def write_results(filename, timeline, metrics):
    with open(filename, "w") as f:
        f.write("=== ZAMAN ÇİZELGESİ ===\n")
        for start, pid, end in timeline:
            f.write(f"[ {start} ] - - {pid} - - [ {end} ]\n")

        f.write("\n=== BEKLEME SÜRELERİ (Waiting Time) ===\n")
        for pid, wt in metrics["waiting_times"].items():
            f.write(f"{pid}: {wt}\n")

        f.write("\n=== TAMAMLANMA SÜRELERİ (Turnaround Time) ===\n")
        for pid, tat in metrics["turnaround_times"].items():
            f.write(f"{pid}: {tat}\n")

        f.write("\n=== ÖZET İSTATİSTİKLER ===\n")
        f.write(f"Maksimum Bekleme Süresi: {metrics['max_waiting']}\n")
        f.write(f"Ortalama Bekleme Süresi: {metrics['avg_waiting']}\n")
        f.write(f"Maksimum Tamamlanma Süresi: {metrics['max_turnaround']}\n")
        f.write(f"Ortalama Tamamlanma Süresi: {metrics['avg_turnaround']}\n")

        f.write("\n=== THROUGHPUT ===\n")
        for T, count in metrics["throughputs"].items():
            f.write(f"T = {T}: {count} süreç tamamlandı\n")

        f.write("\n=== CPU VERİMLİLİĞİ ===\n")
        f.write(f"Ortalama CPU Verimliliği: {metrics['cpu_efficiency']}\n")

        f.write("\n=== BAĞLAM DEĞİŞTİRME ===\n")
        f.write(f"Toplam Bağlam Değiştirme Sayısı: {metrics['context_switches']}\n")


# 1) FCFS


def fcfs_sim(processes):
    processes_sorted = sorted(processes, key=lambda p: (p.arrivalTime, p.processId))

    time = 0
    timeline = []

    for p in processes_sorted:
        if time < p.arrivalTime:
            timeline.append((time, "IDLE", p.arrivalTime))
            time = p.arrivalTime

        start = time
        end = time + p.burstTime

        timeline.append((start, p.processId, end))
        time = end

    return timeline


# 2) SJF NON-PREEMPTIVE


def sjf_nonpreemptive_sim(processes):
    procs = sorted(processes, key=lambda p: p.arrivalTime)
    n = len(procs)
    finished = 0
    time = 0
    idx = 0
    ready = []
    timeline = []

    while finished < n:
        while idx < n and procs[idx].arrivalTime <= time:
            ready.append(procs[idx])
            idx += 1

        if ready:
            ready.sort(key=lambda p: (p.burstTime, p.arrivalTime, p.processId))
            current = ready.pop(0)

            start = time
            if start < current.arrivalTime:
                timeline.append((start, "IDLE", current.arrivalTime))
                start = current.arrivalTime

            end = start + current.burstTime
            timeline.append((start, current.processId, end))

            time = end
            finished += 1
        else:
            if idx < n:
                next_arrival = procs[idx].arrivalTime
                timeline.append((time, "IDLE", next_arrival))
                time = next_arrival
            else:
                break

    return timeline


# 3) SJF PREEMPTIVE


def sjf_preemptive_sim(processes):
    remaining = {p.processId: p.burstTime for p in processes}
    finish_times = {}
    time = 0
    finished = 0
    n = len(processes)

    timeline_units = []

    while finished < n:
        available = [
            p for p in processes if p.arrivalTime <= time and remaining[p.processId] > 0
        ]

        if available:
            available.sort(
                key=lambda p: (remaining[p.processId], p.arrivalTime, p.processId)
            )
            current = available[0]
            pid = current.processId

            timeline_units.append(pid)
            remaining[pid] -= 1

            if remaining[pid] == 0:
                finished += 1
                finish_times[pid] = time + 1

        else:
            timeline_units.append("IDLE")

        time += 1

    timeline = []
    if timeline_units:
        start = 0
        current_pid = timeline_units[0]
        for t in range(1, len(timeline_units)):
            if timeline_units[t] != current_pid:
                timeline.append((start, current_pid, t))
                start = t
                current_pid = timeline_units[t]
        timeline.append((start, current_pid, len(timeline_units)))

    return timeline


# 4) ROUND ROBIN


def round_robin_sim(processes, quantum=4):
    procs = sorted(processes, key=lambda p: p.arrivalTime)
    n = len(procs)

    remaining = {p.processId: p.burstTime for p in processes}
    time = 0
    idx = 0
    queue = []
    finished = 0
    timeline = []

    while idx < n and procs[idx].arrivalTime <= time:
        queue.append(procs[idx])
        idx += 1

    while finished < n:
        if not queue:
            if idx < n:
                next_arrival = procs[idx].arrivalTime
                if time < next_arrival:
                    timeline.append((time, "IDLE", next_arrival))
                    time = next_arrival
                while idx < n and procs[idx].arrivalTime <= time:
                    queue.append(procs[idx])
                    idx += 1
                continue
            else:
                break

        current = queue.pop(0)
        pid = current.processId

        run_time = min(quantum, remaining[pid])
        start = time
        end = time + run_time
        timeline.append((start, pid, end))
        time = end
        remaining[pid] -= run_time

        while idx < n and procs[idx].arrivalTime <= time:
            queue.append(procs[idx])
            idx += 1

        if remaining[pid] > 0:
            queue.append(current)
        else:
            finished += 1

    return timeline


# 5) PRIORITY NON-PREEMPTIVE


def priority_nonpreemptive_sim(processes):
    procs = sorted(processes, key=lambda p: p.arrivalTime)
    n = len(procs)
    finished = 0
    time = 0
    idx = 0
    ready = []
    timeline = []

    while finished < n:
        while idx < n and procs[idx].arrivalTime <= time:
            ready.append(procs[idx])
            idx += 1

        if ready:
            ready.sort(key=lambda p: (p.priority, p.arrivalTime, p.processId))
            current = ready.pop(0)

            start = time
            if start < current.arrivalTime:
                timeline.append((start, "IDLE", current.arrivalTime))
                start = current.arrivalTime

            end = start + current.burstTime
            timeline.append((start, current.processId, end))
            time = end
            finished += 1
        else:
            if idx < n:
                next_arrival = procs[idx].arrivalTime
                timeline.append((time, "IDLE", next_arrival))
                time = next_arrival
            else:
                break

    return timeline


# 6) PRIORITY PREEMPTIVE


def priority_preemptive_sim(processes):
    remaining = {p.processId: p.burstTime for p in processes}
    time = 0
    finished = 0
    n = len(processes)
    timeline_units = []

    while finished < n:
        available = [
            p for p in processes if p.arrivalTime <= time and remaining[p.processId] > 0
        ]

        if available:
            available.sort(key=lambda p: (p.priority, p.arrivalTime, p.processId))
            current = available[0]
            pid = current.processId

            timeline_units.append(pid)
            remaining[pid] -= 1

            if remaining[pid] == 0:
                finished += 1
        else:
            timeline_units.append("IDLE")

        time += 1

    timeline = []
    if timeline_units:
        start = 0
        current_pid = timeline_units[0]
        for t in range(1, len(timeline_units)):
            if timeline_units[t] != current_pid:
                timeline.append((start, current_pid, t))
                start = t
                current_pid = timeline_units[t]
        timeline.append((start, current_pid, len(timeline_units)))

    return timeline


def run_all():
    cases = {
        "case1": "data/odev1_case1.txt",
        "case2": "data/odev1_case2.txt",
    }

    for case_name, path in cases.items():
        print(f"\n=== {case_name} ({path}) ===")
        processes = assignFileLines(path)

        tl = fcfs_sim(processes)
        m = compute_metrics(processes, tl)
        write_results(f"fcfs_{case_name}.txt", tl, m)

        tl = sjf_nonpreemptive_sim(processes)
        m = compute_metrics(processes, tl)
        write_results(f"sjf_nonpreemptive_{case_name}.txt", tl, m)

        tl = sjf_preemptive_sim(processes)
        m = compute_metrics(processes, tl)
        write_results(f"sjf_preemptive_{case_name}.txt", tl, m)

        tl = round_robin_sim(processes, quantum=4)
        m = compute_metrics(processes, tl)
        write_results(f"rr_q4_{case_name}.txt", tl, m)

        tl = priority_nonpreemptive_sim(processes)
        m = compute_metrics(processes, tl)
        write_results(f"priority_nonpreemptive_{case_name}.txt", tl, m)

        tl = priority_preemptive_sim(processes)
        m = compute_metrics(processes, tl)
        write_results(f"priority_preemptive_{case_name}.txt", tl, m)


if __name__ == "__main__":
    run_all()
