"""Window recovery and upload UI tests. No network, visible windows, or project edits."""
import os
from pathlib import Path
import sys
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import manager_windows as windows
import site_manager as manager


class Recovery(unittest.TestCase):
    def test_dialog_on_left_and_upper_displays(self):
        screen = (-1536, 152, 0, 968)
        parent = (-1271, 210, -265, 909)
        self.assertEqual(windows.centered(screen, (820, 572), parent), (-1178, 273, 820, 572))
        self.assertEqual(windows.centered((0, -900, 1600, 0), (800, 600)), (400, -750, 800, 600))
        self.assertEqual(windows.centered(screen, (2000, 1000)), (-1536, 152, 1536, 816))
        self.assertEqual(windows.centered(screen, (500, 250), (-30, 850, 40, 1010)),
                         (-500, 718, 500, 250))

    @unittest.skipUnless(sys.platform == "win32", "Windows desktop coordinates")
    def test_recover_lost_normal_window_and_leave_minimized_window_alone(self):
        root = Mock()
        root.state.return_value = "normal"
        root.winfo_rootx.return_value = root.winfo_rooty.return_value = -32000
        root.winfo_width.return_value, root.winfo_height.return_value = 199, 34
        root.minsize.return_value = (990, 660)
        root.grab_current.return_value = None
        with patch.object(windows, "work_area", return_value=(-1536, 152, 0, 968)):
            windows.check_visible(root)
            root.geometry.assert_called_once_with("990x660+-1263+209")
            root.geometry.reset_mock()
            root.state.return_value = "iconic"
            windows.check_visible(root)
            root.geometry.assert_not_called()
            root.state.return_value = "normal"
            root.winfo_rootx.return_value, root.winfo_rooty.return_value = -1000, 230
            windows.check_visible(root)
            root.geometry.assert_not_called()

    @unittest.skipUnless(sys.platform == "win32", "Windows desktop coordinates")
    def test_missing_modal_does_not_activate_in_background(self):
        root = Mock()
        root.state.return_value = "zoomed"
        modal = Mock(spec=tk.Toplevel)
        modal.winfo_toplevel.return_value = modal
        modal.winfo_ismapped.return_value = False
        root.grab_current.return_value = modal
        with patch.object(windows, "work_area", return_value=(0, 0, 1536, 820)):
            root.focus_displayof.return_value = None
            windows.check_visible(root)
            modal.deiconify.assert_not_called()
            root.focus_displayof.return_value = root
            windows.check_visible(root)
            modal.deiconify.assert_called_once_with()

    def test_second_launch_preserves_owner_and_lock_is_reusable(self):
        with tempfile.TemporaryDirectory() as directory:
            project = manager.SiteProject(directory)
            for _ in range(2):
                with manager.manager_lock(project):
                    with self.assertRaises(manager.AlreadyRunning) as failure:
                        with manager.manager_lock(project):
                            self.fail("second writer admitted")
                    if os.name == "nt":
                        self.assertEqual(failure.exception.pid, os.getpid())
                    with (patch.object(sys, "argv", ["manager", "--project", directory]),
                          patch.object(manager, "restore_running", return_value=0) as restore,
                          patch.object(tk, "Tk") as create, patch.object(manager.messagebox, "showwarning")):
                        status = manager.main()
                        if os.name == "nt":
                            restore.assert_called_once_with(os.getpid(), secondary=False)
                            self.assertEqual(status, 0)
                        create.assert_not_called()

    @unittest.skipUnless(sys.platform == "win32", "Windows desktop coordinates")
    def test_secondary_recovery_never_activates_and_aborts_if_missing(self):
        with (patch.object(windows, "manager_handle", return_value=(9, 123)),
              patch.object(windows, "user") as win,
              patch.object(windows, "secondary_monitor", side_effect=RuntimeError("没有副屏")),
              patch.object(windows, "restore_window") as move):
            win.IsHungAppWindow.return_value = False
            with self.assertRaisesRegex(RuntimeError, "没有副屏"):
                windows.restore_running(45, secondary=True)
            move.assert_not_called()
            win.SetForegroundWindow.assert_not_called()


class Progress(unittest.TestCase):
    def setUp(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        root.withdraw()
        self.addCleanup(root.destroy)
        self.addCleanup(root.update_idletasks)
        self.app = manager.Manager(root, manager.SiteProject())
        self.app.save_state = Mock()
        self.app.project.apply = Mock(side_effect=AssertionError("unexpected project write"))
        self.app.tabs.select(self.app.release)
        self.draft = manager.contents(self.app.release.draft)

    def wait_for_job(self):
        deadline = time.monotonic() + 5
        while self.app.busy and time.monotonic() < deadline:
            self.app.root.update()
            time.sleep(0.01)
        self.assertFalse(self.app.busy)
        self.assertIsNone(self.app.root.grab_current())
        self.assertTrue(all(self.app.tabs.tab(t, "state") == "normal" for t in self.app.tabs.tabs()))

    def test_failed_upload_and_retry_do_not_trap_the_editor(self):
        app = self.app
        callback = Mock()
        with patch.object(manager.subprocess, "Popen") as run:
            process = run.return_value.__enter__.return_value
            process.stdout = ["连接中断\n"] * 260
            process.wait.return_value = 128
            app.run_job("GitHub 上传", [], callback)
            self.assertEqual(app.tabs.select(), str(app.job_tab))
            self.assertIsNone(app.root.grab_current())
            self.assertFalse(any(isinstance(w, tk.Toplevel) for w in app.root.winfo_children()))
            app.close()
            self.assertTrue(app.close_after_job.get())
            app.close_after_job.set(False)
            app.run_job("GitHub 上传", [], callback)
            self.wait_for_job()
            callback.assert_not_called()
            self.assertIn("未完成", app.status.get())
            self.assertEqual(manager.contents(app.release.draft), self.draft)
            self.assertEqual(run.call_count, 1)
            self.assertEqual(app.dismiss_job(), "break")
            self.assertEqual(app.tabs.select(), str(app.release))
            process.wait.return_value = 0
            process.stdout = ["完成\n"]
            app.run_job("GitHub 上传", [], callback)
            self.wait_for_job()
            callback.assert_called_once_with()
            self.assertEqual(len(app.tabs.tabs()), 5)
            app.dismiss_job()
            self.assertEqual(len(app.tabs.tabs()), 4)

    def test_worker_exception_and_deferred_exit(self):
        app = self.app
        with patch.object(manager.subprocess, "Popen", side_effect=RuntimeError("无法启动")):
            app.run_job("本机预览", [], self.fail)
            app.close()
            with patch.object(app, "close") as exit_now:
                self.wait_for_job()
                exit_now.assert_called_once_with()
            self.assertIn("未完成", app.status.get())

    def test_native_dialog_accepts_negative_coordinates(self):
        root = self.app.root
        with patch.object(windows, "work_area", return_value=(-1536, 152, 0, 968)):
            dialog = manager.tm_window(root, "新增课程", 780, 610)
            self.assertIn("+-", dialog.geometry())
            dialog.destroy()
            self.assertIsNone(root.grab_current())


if __name__ == "__main__":
    unittest.main()
