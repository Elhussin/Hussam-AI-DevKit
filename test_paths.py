import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from html.parser import HTMLParser
import dashboard
import hub
import install
import relocation


class Migration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.old = self.base/"old"
        self.new = self.base/"مشروع جديد"
        self.file = self.base/"projects.json"
        p = patch.object(hub,"STATE",self.base/"state")
        p.start()
        self.addCleanup(p.stop)
        subprocess.run(["git","init","-q",self.old],check=True)
        install.sync(self.old,"init",True)
        hub.save(self.file,{"projects":["old"],"extra":True})
        hub.save(hub.folder(self.old)/"activity.json",{"tasks":{"a":"note"},"sessions":{}})
        self.old.rename(self.new)

    def test_preview(self):
        before = self.file.read_bytes()
        relocation.migrate(self.file,self.old,self.new)
        self.assertEqual(self.file.read_bytes(),before)
        self.assertFalse(hub.folder(self.new).exists())

    def test_restore_after_move(self):
        relocation.migrate(self.file,self.old,self.new,True)
        self.assertEqual(hub.registry(self.file),[self.new])
        self.assertTrue(install.read(self.file)["extra"])
        self.assertEqual(hub.status(self.new)["tasks"]["a"],"note")
        hub.rollback(self.new,True)
        self.assertFalse((self.new/install.LOCK).exists())
        self.assertEqual(len(list((hub.STATE/"registry-history").glob("*.json"))),1)

    def test_no_merge(self):
        hub.folder(self.new).mkdir()
        with self.assertRaises(ValueError):
            relocation.migrate(self.file,self.old,self.new,True)

    def test_old_exists(self):
        subprocess.run(["git","init","-q",self.old],check=True)
        with self.assertRaises(ValueError):
            relocation.migrate(self.file,self.old,self.new,True)

    def test_duplicate_scan(self):
        hub.save(self.file,{"projects":["old",str(self.new)]})
        relocation.migrate(self.file,self.old,self.new,True)
        self.assertEqual(len(install.read(self.file)["projects"]),1)

    def test_empty_guide(self):
        class Parser(HTMLParser):
            tags=[]
            def handle_starttag(self,tag,attrs):
                self.tags.append(tag)
        parser=Parser()
        page=dashboard.render([])
        parser.feed(page)
        self.assertEqual(parser.tags.count("details"),10)
        self.assertEqual(parser.tags.count("summary"),10)
        self.assertNotIn("script",parser.tags)
        self.assertIn("relocate",page)
