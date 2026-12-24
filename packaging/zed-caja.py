# Zed Caja Extension
# Installed by the optional zed-caja RPM subpackage.

from gi.repository import Caja, GObject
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


class ZedCajaExtension(Caja.MenuProvider, GObject.GObject):
    def _open(self, files):
        paths = _local_paths(files)
        if paths:
            subprocess.Popen([ZED, *paths], close_fds=True)

    def get_file_items(self, window, files):
        if not _local_paths(files):
            return []
        item = Caja.MenuItem(
            name="ZedCaja::OpenSelected",
            label="Open in Zed",
            tip="Open the selected local files and folders in Zed",
        )
        item.connect("activate", lambda _item: self._open(files))
        return [item]

    def get_background_items(self, window, current_folder):
        if not _local_paths([current_folder]):
            return []
        item = Caja.MenuItem(
            name="ZedCaja::OpenCurrentFolder",
            label="Open Folder in Zed",
            tip="Open the current folder in Zed",
        )
        item.connect("activate", lambda _item: self._open([current_folder]))
        return [item]
