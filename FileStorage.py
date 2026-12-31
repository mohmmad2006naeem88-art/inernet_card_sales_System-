import os


class FileStorage:
    def __init__(self, folder_path="data"):
        self.folder_path = folder_path
        os.makedirs(self.folder_path, exist_ok=True)

    def _atomic_write(self, path, lines):
        tmp_path = path + ".tmp"
        f = open(tmp_path, "w", encoding="utf-8")
        for line in lines:
            f.write(line + "\n")
        f.close()
        os.replace(tmp_path, path)

    def save_all(self, data):
        for filename, lines in data.items():
            path = os.path.join(self.folder_path, filename)
            self._atomic_write(path, lines)

    def load_all(self):
        result = {}
        if not os.path.exists(self.folder_path):
            return result

        for name in os.listdir(self.folder_path):
            if name.endswith(".tmp"):
                continue
            path = os.path.join(self.folder_path, name)
            if not os.path.isfile(path):
                continue

            f = open(path, "r", encoding="utf-8")
            lines = []
            for line in f:
                clean = line.strip()
                if clean != "":
                    lines.append(clean)
            f.close()
            result[name] = lines

        return result
