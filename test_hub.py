import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import subprocess
import hub
import install
import dashboard


class Suite(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base/"demo"
        self.db = base/"projects.json"
        subprocess.run(["git","init","-q",self.root],check=True)
        p = patch.object(hub,"STATE",base/"state")
        p.start()
        self.addCleanup(p.stop)

    def test_scan(self):
        args = SimpleNamespace(path=self.root.parent,registry=self.db,apply=False,depth=2)
        hub.scan(args)
        self.assertFalse(self.db.exists())
        args.apply=True
        hub.scan(args)
        hub.scan(args)
        self.assertEqual(hub.registry(self.db),[self.root.resolve()])

    def test_restore(self):
        install.sync(self.root,"init",True)
        file = self.root/".hussam/project.json"
        before = file.read_bytes()
        (self.root/".hussam/local.json").write_text('{"add":["next"]}')
        install.sync(self.root,"update",True)
        hub.rollback(self.root,False)
        self.assertNotEqual(file.read_bytes(),before)
        hub.rollback(self.root,True)
        self.assertEqual(file.read_bytes(),before)
        self.assertFalse((self.root/".agents/skills/hussam-next/SKILL.md").exists())

    def test_refuse_changed(self):
        install.sync(self.root,"init",True)
        p = self.root/".hussam/agent.py"
        p.write_text("mine")
        with self.assertRaises(ValueError):
            hub.rollback(self.root,True)
        self.assertEqual(p.read_text(),"mine")
        self.assertTrue((self.root/install.LOCK).exists())

    def test_usage(self):
        f=self.root/"events.jsonl"
        f.write_text('{"type":"turn.completed","usage":{"input_tokens":120,"cached_input_tokens":100,"output_tokens":20}}\n'*2)
        a=SimpleNamespace(path=self.root,cmd="usage",file=f)
        hub.activity(a)
        hub.activity(a)
        self.assertEqual(len(hub.status(self.root)["sessions"]),1)
        self.assertIn("280",dashboard.render([self.root]))

    def test_missing(self):
        f=self.root/"empty"
        f.write_text("{}")
        with self.assertRaises(ValueError):
            hub.usage(f)

    def test_escaped(self):
        hub.activity(SimpleNamespace(cmd="task",path=self.root,id="A",title="<script>",note="",status="doing"))
        page=dashboard.render([self.root])
        self.assertIn("&lt;script&gt;",page)
        self.assertNotIn("<script>",page)

    def test_latest(self):
        with patch("subprocess.check_output",return_value="sha refs/tags/v2.10.0\nsha refs/tags/v2.3.0\n"),patch("builtins.print") as out:
            hub.latest()
            self.assertIn("2.10.0",out.call_args.args)
