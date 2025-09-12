"""
Format utils

"""

class ValueUnit:
    def __init__(self, value, unit = None, label = None):
        self.value = str(value)
        self.unit = str(unit)
        self.label = str(label)
    
    def __str__(self):
        output = ""
        if self.label != "None":
            output += f"{self.label}: "
        output += str(self.value)
        if self.unit != "None":
            output += f"[{self.unit}]"
        return output
