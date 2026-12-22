import json

class Data:
    def __init__(self):
        self.data = []

    def save(self):
        with open("data.json", "w") as file:
            file.write("[\n")

            for i, round_data in enumerate(self.data):
                file.write("    " + json.dumps(round_data))

                if i < len(self.data) - 1:
                    file.write(",")

                file.write("\n")

            file.write("]")

    def load(self):
        with open("data.json", "r") as file:
            self.data = json.load(file)