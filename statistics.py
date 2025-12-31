"""
Statistics calculation module for CubePulse.
"""

def calculate_average_of_n(times, n):
    """
    Calculate the average of n solves, removing the best and worst times.
    """
    if len(times) < n:
        return None

    recent_times = times[-n:]
    sorted_times = sorted(recent_times)
    trimmed_times = sorted_times[1:-1]

    return sum(trimmed_times) / len(trimmed_times)


def calculate_best_ao5(solves):
    """
    Calculate the best Ao5 from a list of solves.
    """
    # Filter DNFs
    valid_times = [solve["time"] for solve in solves if not solve["dnf"]]

    if len(valid_times) < 5:
        return None

    # Calculate all ao5s
    best_ao5 = None

    for i in range(len(valid_times) - 4):
        current_ao5 = calculate_average_of_n(valid_times[i:i+5], 5)
        if current_ao5 is not None:
            if best_ao5 is None or current_ao5 < best_ao5:
                best_ao5 = current_ao5

    return best_ao5


def calculate_best_ao12(solves):
    """
    Calculate the best Ao12 from a list of solves.
    """
    # Filter DNFs
    valid_times = [solve["time"] for solve in solves if not solve["dnf"]]

    if len(valid_times) < 12:
        return None

    # Calculate all ao12s
    best_ao12 = None

    for i in range(len(valid_times) - 11):
        current_ao12 = calculate_average_of_n(valid_times[i:i+12], 12)
        if current_ao12 is not None:
            if best_ao12 is None or current_ao12 < best_ao12:
                best_ao12 = current_ao12

    return best_ao12


def calculate_current_ao5(solves):
    """
    Calculate the current Ao5 (last 5 solves).
    """
    # Filter DNFs
    valid_times = [solve["time"] for solve in solves if not solve["dnf"]]

    return calculate_average_of_n(valid_times, 5)


def calculate_current_ao12(solves):
    """
    Calculate the current Ao12 (last 12 solves).
    """
    # Filter DNFs
    valid_times = [solve["time"] for solve in solves if not solve["dnf"]]

    return calculate_average_of_n(valid_times, 12)


def calculate_session_statistics(solves):
    """
    Calculate statistics for a session.
    """
    valid_solves = [s for s in solves if not s["dnf"]]
    valid_times = [s["time"] for s in valid_solves]

    if not valid_times:
        return {
            "total": len(solves),
            "avg": 0,
            "best": 0,
            "worst": 0,
            "best_ao5": None,
            "best_ao12": None,
            "current_ao5": None,
            "current_ao12": None
        }

    return {
        "total": len(solves),
        "avg": sum(valid_times) / len(valid_times),
        "best": min(valid_times),
        "worst": max(valid_times),
        "best_ao5": calculate_best_ao5(solves),
        "best_ao12": calculate_best_ao12(solves),
        "current_ao5": calculate_current_ao5(solves),
        "current_ao12": calculate_current_ao12(solves)
    }


if __name__ == "__main__":
    test_solves = [
        {"time": 15.23, "dnf": False},
        {"time": 14.56, "dnf": False},
        {"time": 16.78, "dnf": False},
        {"time": 13.45, "dnf": False},
        {"time": 15.90, "dnf": False},
        {"time": 14.23, "dnf": False},
        {"time": 15.67, "dnf": False},
        {"time": 13.89, "dnf": False},
        {"time": 16.12, "dnf": False},
        {"time": 14.78, "dnf": False},
        {"time": 15.34, "dnf": False},
        {"time": 14.01, "dnf": False},
    ]

    stats = calculate_session_statistics(test_solves)
    print("Session Statistics:")
    print(f"Total solves: {stats['total']}")
    print(f"Average: {stats['avg']:.2f}s")
    print(f"Best: {stats['best']:.2f}s")
    print(f"Worst: {stats['worst']:.2f}s")
    print(f"Best Ao5: {stats['best_ao5']:.2f}s" if stats['best_ao5'] else "Best Ao5: N/A")
    print(f"Best Ao12: {stats['best_ao12']:.2f}s" if stats['best_ao12'] else "Best Ao12: N/A")
    print(f"Current Ao5: {stats['current_ao5']:.2f}s" if stats['current_ao5'] else "Current Ao5: N/A")
    print(f"Current Ao12: {stats['current_ao12']:.2f}s" if stats['current_ao12'] else "Current Ao12: N/A")
