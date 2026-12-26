# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Mr-Aurevo-X

"""The WebView2 profile of the elevated hub: only in folders administrators control
(an elevated process never writes where the user can). Same scheme as Dashboard."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows folder rights")

import admin_folders as af  # noqa: E402


class ElevatedProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        self.sid = af.current_user_sid()
        # These tests run without admin rights: the folders are owned by this user,
        # who must also be able to create the next one. The real run uses PARENT_SDDL.
        self.me = frozenset({self.sid})
        self.parent = af.PARENT_SDDL + f"(A;OICI;FA;;;{self.sid})"

    def make(self) -> Path:
        return af.elevated_profile_dir(self.base, self.sid, self.me, self.parent, self.sid)

    def test_folders_and_rights(self) -> None:
        leaf = self.make()
        self.assertEqual(leaf, self.base / "Mr-Aurevo-X" / "Hub-Reseau" / "WebView2" / self.sid)
        for folder in (self.base / "Mr-Aurevo-X", self.base / "Mr-Aurevo-X" / "Hub-Reseau", leaf.parent):
            self.assertTrue(af.dacl_sddl(folder).startswith(af.PARENT_SDDL))
        dacl = af.dacl_sddl(leaf)
        self.assertEqual(dacl, af.LEAF_SDDL.format(sid=self.sid))
        self.assertNotIn(";;;BU)", dacl)  # other users: nothing
        self.assertEqual(self.make(), leaf)  # second run reuses it

    def test_production_rights(self) -> None:
        self.assertEqual(af.PARENT_SDDL, "D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)")
        self.assertEqual(af.TRUSTED_OWNERS, frozenset({"S-1-5-18", "S-1-5-32-544"}))
        # Only the leaf lets the user write: on the leaf itself no DELETE (0x10000),
        # WRITE_DAC (0x40000) or WRITE_OWNER (0x80000).
        self.assertEqual(0x1201FF & 0xD0000, 0)
        self.assertIn("(A;;0x1201ff;;;{sid})", af.LEAF_SDDL)
        self.assertNotIn(";;;BU)", af.LEAF_SDDL)
        self.assertNotIn("(A;OICI;0x1200a9;;;BU)(A", af.PARENT_SDDL)  # users only read on the way

    def test_folder_owned_by_someone_else_is_refused(self) -> None:
        (self.base / "Mr-Aurevo-X").mkdir()  # owned by this user, who is not a trusted owner here
        with self.assertRaises(af.FolderError):
            af.elevated_profile_dir(self.base, "S-1-5-21-1-2-3-1001")  # another user's run

    def test_link_on_the_way_is_refused(self) -> None:
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        (self.base / "Mr-Aurevo-X").mkdir()
        link = self.base / "Mr-Aurevo-X" / "Hub-Reseau"
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(elsewhere)],
                              capture_output=True, check=False)
        if made.returncode != 0:
            self.skipTest("junction not available")
        self.addCleanup(link.rmdir)
        with self.assertRaises(af.FolderError):
            self.make()
        self.assertEqual(list(elsewhere.iterdir()), [])  # nothing created through the link

    def test_bad_sid_is_refused(self) -> None:
        for sid in ("S-1-5-21-1-..\\x", "Everyone", "S-1-5-21-1)(A;;FA;;;WD"):
            with self.subTest(sid=sid), self.assertRaises(af.FolderError):
                af.elevated_profile_dir(self.base, sid, self.me, self.parent)

    @pytest.mark.real_program_data
    def test_program_data_comes_from_the_windows_api(self) -> None:
        with unittest.mock.patch.dict("os.environ", {"ProgramData": str(self.base), "PROGRAMDATA": str(self.base)}):
            self.assertNotEqual(af.program_data(), self.base)


class TakeOverTests(unittest.TestCase):
    """A folder the user created first under %ProgramData% (any program can) is taken
    over by the elevated hub instead of blocking it, without following links."""

    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        self.sid = af.current_user_sid()
        self.sddl = af.PARENT_SDDL + f"(A;OICI;FA;;;{self.sid})"

    def junction(self, link: Path, target: Path) -> None:
        if subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                          capture_output=True, check=False).returncode != 0:
            self.skipTest("junction not available")
        self.addCleanup(lambda: link.rmdir() if link.exists() else None)

    @staticmethod
    def rights(path: Path) -> str:
        """The ACEs of a DACL, without the inherited / protected marks."""
        return re.sub(r"ID(?=[;A-Z]*;)", "", af.dacl_sddl(path)).replace("D:P", "D:")

    def test_takes_over_without_touching_what_it_holds(self) -> None:
        folder = self.base / "Mr-Aurevo-X"
        (folder / "child" / "grand").mkdir(parents=True)
        (folder / "file.txt").write_bytes(b"x")
        outside = self.base / "outside"
        (outside / "inner").mkdir(parents=True)
        self.junction(folder / "link", outside)
        inside = [folder / "child", folder / "file.txt"]
        untouched = [folder / "child" / "grand", outside, outside / "inner"]
        rights = {p: self.rights(p) for p in inside}
        exact = {p: af.dacl_sddl(p) for p in untouched}
        self.assertFalse(af.dacl_sddl(folder).startswith("D:P"))
        af.take_over_dir(folder, self.sddl, self.sid, self.sid)
        self.assertEqual(af.dacl_sddl(folder), self.sddl)
        self.assertEqual(af.owner_sid(folder), self.sid)
        self.assertEqual({p: self.rights(p) for p in inside}, rights)
        self.assertEqual({p: af.dacl_sddl(p) for p in untouched}, exact)  # deeper, and through the link

    def test_junction_is_refused(self) -> None:
        outside = self.base / "outside"
        outside.mkdir()
        before = af.dacl_sddl(outside)
        self.junction(self.base / "Mr-Aurevo-X", outside)
        with self.assertRaises(af.FolderError):
            af.take_over_dir(self.base / "Mr-Aurevo-X", self.sddl, self.sid, self.sid)
        self.assertEqual(af.dacl_sddl(outside), before)

    def test_other_owner_is_refused(self) -> None:
        folder = self.base / "Mr-Aurevo-X"
        folder.mkdir()
        before = af.dacl_sddl(folder)
        with self.assertRaises(af.FolderError):
            af.take_over_dir(folder, self.sddl, "S-1-5-21-1-2-3-1001", self.sid)
        self.assertEqual(af.dacl_sddl(folder), before)

    def test_protected_dir_takes_over_only_for_the_user(self) -> None:
        folder = self.base / "x"
        folder.mkdir()
        (folder / "planted.json").write_bytes(b"x")
        with unittest.mock.patch.object(af, "take_over_dir") as took, \
             unittest.mock.patch.object(af, "owner_sid", side_effect=[self.sid, "S-1-5-32-544"]):
            af._protected_dir(folder, self.sddl, af.TRUSTED_OWNERS, self.sid, self.sid)
        took.assert_called_once_with(folder, self.sddl, self.sid, self.sid)
        # What a program of the user had put there is never used: kept aside, in a new folder.
        self.assertEqual(list(folder.iterdir()), [])
        self.assertEqual([p.read_bytes() for p in self.base.glob("x.old-*/planted.json")], [b"x"])
        with unittest.mock.patch.object(af, "take_over_dir"), \
             unittest.mock.patch.object(af, "owner_sid", return_value=self.sid), \
             self.assertRaises(af.FolderError):
            af._protected_dir(folder, self.sddl, af.TRUSTED_OWNERS, self.sid, self.sid)  # still not admin-owned
        with self.assertRaises(af.FolderError):
            af._protected_dir(folder, self.sddl, af.TRUSTED_OWNERS)  # no user given: refused

    def test_every_folder_of_the_chain_may_be_taken_over_for_this_user_only(self) -> None:
        with unittest.mock.patch.object(af, "_protected_dir") as made:
            af.elevated_profile_dir(self.base, self.sid)
        self.assertEqual(len(made.call_args_list), 4)
        for call in made.call_args_list:
            self.assertEqual(call.args[2:], (af.TRUSTED_OWNERS, self.sid, "BA"))
        self.assertEqual(made.call_args_list[-1].args[1], af.LEAF_SDDL.format(sid=self.sid))


class UserProfileTests(unittest.TestCase):
    def test_local_appdata(self) -> None:
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        self.assertEqual(af.user_profile_dir(base), base / "Mr-Aurevo-X" / "Hub-Reseau" / "WebView2")
