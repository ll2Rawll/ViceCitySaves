"""Exercise Pages publication against a local bare remote, never GitHub."""
import importlib.util
from pathlib import Path
import subprocess
import pytest

ROOT=Path(__file__).resolve().parents[1]


def test_publish_selected_branch_preserves_main_and_pages_history(tmp_path):
    remote=tmp_path/'remote.git';repo=tmp_path/'repo'
    subprocess.run(['git','init','--bare',str(remote)],check=True,capture_output=True)
    subprocess.run(['git','init','-b','main',str(repo)],check=True,capture_output=True)
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=repo,text=True,stderr=subprocess.PIPE).strip()
    git('config','user.name','Site test');git('config','user.email','site-test@example.invalid')
    git('remote','add','origin',str(remote));(repo/'website').mkdir()
    page=repo/'website/index.html';page.write_text('stable')
    git('add','.');git('commit','-m','Stable source');git('push','origin','main')
    main=git('rev-parse','HEAD')
    spec=importlib.util.spec_from_file_location('site_publisher',ROOT/'scripts/publish_download_site.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.ROOT=repo
    module.publish(True)
    first=git('ls-remote','origin','refs/heads/gh-pages').split()[0]
    git('checkout','-b','feature/trailer');page.write_text('trailer')
    git('add','.');git('commit','-m','Trailer');git('push','origin','feature/trailer')
    with pytest.raises(SystemExit,match='origin/main'):
        module.publish(True)
    assert git('ls-remote','origin','refs/heads/gh-pages').split()[0]==first
    module.publish(True,source_branch='feature/trailer')
    latest=git('ls-remote','origin','refs/heads/gh-pages').split()[0]
    assert git('rev-parse',latest+'^')==first
    assert git('rev-parse',latest+'^{tree}')==git('rev-parse','HEAD:website')
    assert git('ls-remote','origin','refs/heads/main').split()[0]==main
    page.write_text('uncommitted')
    with pytest.raises(SystemExit,match='Commit the website'):
        module.publish(True,source_branch='feature/trailer')
    assert git('ls-remote','origin','refs/heads/gh-pages').split()[0]==latest
