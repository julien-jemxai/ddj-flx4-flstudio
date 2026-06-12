calls = []

def setParamValue(value, paramIndex, index, slotIndex=-1):
    calls.append(("setParamValue", value, paramIndex, index, slotIndex))
