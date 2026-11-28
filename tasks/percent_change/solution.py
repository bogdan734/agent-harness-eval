def percent_change(old, new):
    if old == 0:
        raise ValueError("change from zero is undefined")
    return (new - old) / abs(old) * 100
