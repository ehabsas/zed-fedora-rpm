# Zed Nautilus Extension
# Installed by the optional zed-nautilus RPM subpackage.

from gi.repository import GObject, Nautilus
import subprocess

ZED = "/usr/bin/zed"


def _local_paths(files):
    paths = []
    for file_info in files:
        location = file_info.get_location()
        path = location.get_path() if location is not None else None
        if path:
            paths.append(path)
    return paths


class ZedExtension(GObject.GObject, Nautilus.MenuProvider):
    def _open(self, files):
        paths = _local_paths(files)
        if paths:
            subprocess.Popen([ZED, *paths], close_fds=True)

    def get_file_items(self, *args):
        files = args[-1]
        if not _local_paths(files):
            return []

        item = Nautilus.MenuItem(
            name="ZedOpen",
            label="Open in Zed",
            tip="Opens the selected local files and folders with Zed",
        )
        item.connect("activate", lambda _item: self._open(files))
        return [item]

    def get_background_items(self, *args):
        file_info = args[-1]
        if not _local_paths([file_info]):
            return []

        item = Nautilus.MenuItem(
            name="ZedOpenBackground",
            label="Open Folder in Zed",
            tip="Opens the current folder in Zed",
        )
        item.connect("activate", lambda _item: self._open([file_info]))
        return [item]
