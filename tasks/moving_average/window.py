def moving_average(values, size):
    return [sum(values[i : i + size]) / size for i in range(len(values) - size)]
