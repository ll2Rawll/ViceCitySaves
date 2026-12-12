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


def test_mobile_publication_only_includes_editor_and_preserves_home(tmp_path):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=tmp_path, text=True).strip()

    git('init', '-b', 'main')
    (tmp_path/'website').mkdir()
    (tmp_path/'website/index.html').write_text('home')
    (tmp_path/'mobile').mkdir()
    (tmp_path/'mobile/build.py').write_text(
        "from pathlib import Path\n"
        "p = Path('build_out/mobile/site/mobile')\n"
        "p.mkdir(exist_ok=True, parents=True)\n"
        "(p / 'index.html').write_text('app')\n"
        "(p.parent / 'private.txt').write_text('excluded')\n")
    git('add', '.')
    git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-m', 'Base')
    spec = importlib.util.spec_from_file_location('publisher', ROOT/'scripts/publish_download_site.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = tmp_path
    tree = module.website_tree()
    assert git('ls-tree', '-r', '--name-only', tree).splitlines() == ['index.html', 'mobile/index.html']
    assert git('show', tree + ':index.html') == 'home'
    assert git('show', tree + ':mobile/index.html') == 'app'
    assert git('write-tree') == git('rev-parse', 'HEAD^{tree}')
    assert tree == module.website_tree()
