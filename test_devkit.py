import tempfile
import os
import subprocess
import unittest
import sys
from pathlib import Path
import json
import install


class Kit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.repo("store 1")

    def repo(self,name):
        p = self.base/name
        subprocess.run(["git","init","-q",str(p)],check=True)
        (p/"package.json").write_text('{"dependencies":{"next":"*","react":"*"},"scripts":{"test":"ignored"}}')
        (p/"AGENTS.md").write_text("preserve")
        install.git(p,"add",".")
        return p

    def call(self,*args,code=0):
        r = subprocess.run([sys.executable,str(install.HOME/"install.py"),*args],capture_output=True,env=dict(os.environ,HUSSAM_STATE=str(self.base/"private")))
        self.assertEqual(r.returncode,code,(r.stdout,r.stderr))
        return r.stdout

    def init(self):
        self.call("init",self.root,"--apply")

    def test_preview(self):
        self.call("init",self.root)
        self.assertFalse((self.root/".hussam").exists())

    def test_stack(self):
        for name,body in [("backend/manage.py",""),("backend/pdm.lock",""),("cms/package.json",'{"dependencies":{"@strapi/strapi":"*"}}'),("Dockerfile","")]:
            p = self.root/name
            p.parent.mkdir(exist_ok=True)
            p.write_text(body)
        install.git(self.root,"add",".")
        self.assertTrue({"next","strapi","react","django","docker"} <= set(install.detect(self.root)["profiles"]))

    def test_repeat(self):
        self.init()
        self.assertIn(b"APPLY []",self.call("update",self.root,"--apply"))
        self.assertEqual((self.root/"AGENTS.md").read_text(),"preserve")

    def test_collision(self):
        p = self.root/".hussam/agent.py"
        p.parent.mkdir()
        p.write_text("mine")
        self.call("init",self.root,"--apply",code=2)
        self.assertEqual(p.read_text(),"mine")
        self.assertFalse((self.root/".agents").exists())

    def test_batch(self):
        self.init()
        p = self.root/".hussam/agent.py"
        p.write_text("mine")
        other = self.repo("other")
        self.call("init",other,"--apply")
        local = other/".hussam/local.json"
        local.write_text('{"add":["commerce"]}')
        config = self.base/"projects.json"
        config.write_text(json.dumps(dict(projects=["store 1","other"])))
        self.call("update-all",config,"--apply",code=2)
        self.assertEqual(p.read_text(),"mine")
        self.assertIn("commerce",local.read_text())
        self.assertTrue((other/".agents/skills/hussam-commerce/SKILL.md").exists())

    def test_link(self):
        try:
            (self.root/".agents").symlink_to(self.base,target_is_directory=True)
        except OSError:
            self.skipTest("symlink permission")
        self.call("init",self.root,"--apply",code=2)

    def test_exit(self):
        self.init()
        r = subprocess.run([sys.executable,self.root/".hussam/agent.py","short",sys.executable,"-c","import sys;sys.exit(9)"])
        self.assertEqual(r.returncode,9)

    def test_osm(self):
        p = self.root/"docs/rebuild"
        p.mkdir(parents=True)
        (p/"STATUS.json").write_text('{"next_step":"R10-M05"}')
        (self.root/"rebuild").mkdir()
        (self.root/"rebuild/manage.py").touch()
        install.git(self.root,"add",".")
        self.init()
        self.assertIn(b"R10-M05",subprocess.check_output([sys.executable,self.root/".hussam/agent.py","brief"]))
