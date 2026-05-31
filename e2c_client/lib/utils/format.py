"""
Format utils

"""


class ValueUnit:
    def __init__(self, value, unit=None, label=None, show_unit=False):
        self.value = str(value)
        self.unit = str(unit)
        self.label = str(label)
        self.show_unit = show_unit

    def __str__(self):
        output = ""
        if self.label != "None":
            output += f"{self.label}: "
        output += str(self.value)
        if self.unit != "None" and self.show_unit:
            output += f"[{self.unit}]"
        return output
