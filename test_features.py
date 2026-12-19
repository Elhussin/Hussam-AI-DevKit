import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import features
import hub
import identity
import install


class Features(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name).resolve()
        state=patch.object(hub,"STATE",self.base/"state")
        state.start()
        self.addCleanup(state.stop)
        self.root=self.base/"test repo"
        subprocess.run(["git","init","-q",self.root],check=True)

    def test_switch_and_restore(self):
        install.sync(self.root,"init",True)
        p=self.root/".agents/skills/hussam-review/SKILL.md"
        original=p.read_bytes()
        install.sync(self.root,"update",True,{"commerce"})
        self.assertFalse(p.exists())
        self.assertTrue((self.root/".agents/skills/hussam-commerce/SKILL.md").exists())
        hub.rollback(self.root,True)
        self.assertEqual(p.read_bytes(),original)

    def test_modified_skill(self):
        install.sync(self.root,"init",True)
        p=self.root/".agents/skills/hussam-review/SKILL.md"
        p.write_text("mine")
        self.assertEqual(install.sync(self.root,"update",True,set()),2)
        self.assertEqual(p.read_text(),"mine")

    @patch("features.shutil.which",return_value="available")
    def test_mcp(self,_):
        p=self.root/".codex/config.toml"
        p.parent.mkdir()
        p.write_bytes(b'profile = "local"\n')
        features.mcp(self.root,{"serena","context7"})
        self.assertEqual(features.mcp(self.root),{"serena","context7"})
        features.mcp(self.root,set())
        self.assertEqual(p.read_bytes(),b'profile = "local"\n')
        hub.rollback(self.root,True)
        self.assertEqual(features.mcp(self.root),{"serena","context7"})

    def test_preserve_manual(self):
        p=self.root/".codex/config.toml"
        p.parent.mkdir()
        p.write_text('[mcp_servers.serena]\ncommand="custom"')
        with self.assertRaises(ValueError):
            features.mcp(self.root,set())
        self.assertIn("custom",p.read_text())

    def test_match(self):
        registry=self.base/"projects.json"
        identity.register(registry,[self.root],True)
        dest=self.base/"new"
        self.root.rename(dest)
        self.assertEqual(features.find_moves(registry,self.base),{self.root:[dest]})

    def test_update_guard(self):
        with patch("features.subprocess.check_output",return_value="modified"):
            with patch.object(hub,"HOME",self.root):
                with self.assertRaises(ValueError):
                    features.upgrade()
