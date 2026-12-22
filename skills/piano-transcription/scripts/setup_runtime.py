"""Explicit installation for CPython 3.11 on Linux x86-64. Inference never calls this script."""
import argparse
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import venv

from runtime import BYTE, HASHES, location, preflight, verify_file


CPU = 'https://download.pytorch.org/whl/cpu/'
DUET_CODE = 'ba5a21466fba4c70c60e851cff65ae47c96de963'
DUET_MODEL = '27e1ed4d66c5e36fdc656517317ffeb65e6fc58e'
PACKAGES = {
    'bytedance': [
        'torch==2.4.1+cpu', 'numpy==1.26.4', 'librosa==0.11.0',
        'torchlibrosa==0.1.0', 'piano-transcription-inference==0.0.6',
    ],
    'duet': [
        'torch==2.8.0+cpu', 'torchaudio==2.8.0+cpu', 'numpy==1.26.4',
        'transkun==2.0.1', 'moduleconf==0.1.4',
        f'duet-score @ https://github.com/wei-zeng98/DuET/archive/{DUET_CODE}.zip',
    ],
}
SOURCES = {
    BYTE: 'https://zenodo.org/records/4034264/files/CRNN_note_F1%3D0.9677_pedal_F1%3D0.9186.pth?download=1',
    **{f'models/duet/{name}': f'https://huggingface.co/Wayne42/DuET/resolve/{DUET_MODEL}/{name}'
       for name in ('config.json', 'model.safetensors')},
}


def install_env(root, label):
    env = root / 'envs' / label
    if env.exists() and not (env / 'pyvenv.cfg').is_file():
        raise ValueError(f'不是虚拟环境：{env}')
    if not env.exists():
        venv.create(env, with_pip=True)
    pip = [str(env / 'bin/python'), '-I', '-m', 'pip', '--disable-pip-version-check']
    subprocess.run([*pip, 'install', 'pip>=24', 'setuptools>=69', 'wheel'], check=True)
    subprocess.run([*pip, 'install', '--extra-index-url', CPU, *PACKAGES[label]], check=True)
    subprocess.run([*pip, 'check'], check=True)


def provision(root, filename, source):
    dest = root / filename
    if dest.exists():
        verify_file(dest, HASHES[filename])
        return
    dest.parent.mkdir(exist_ok=True, parents=True)
    print(f'安装并校验 {filename}', flush=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as staging:
        tmp = Path(staging) / 'download'
        reader = source.open('rb') if isinstance(source, Path) else urllib.request.urlopen(source, timeout=120)
        with reader, tmp.open('wb') as f:
            shutil.copyfileobj(reader, f)
        verify_file(tmp, HASHES[filename])
        dest.hardlink_to(tmp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--weights-from', type=Path, help='从已有 models/ 目录复制 ByteDance 和 DuET 文件')
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 11) or sys.platform != 'linux' or platform.machine() != 'x86_64':
        parser.error('安装器支持 Linux x86-64 + CPython 3.11')
    if not args.project.is_dir() or not shutil.which('ffmpeg'):
        parser.error('需要已存在的项目目录和 PATH 中的 FFmpeg')
    try:
        root = location(args.project.resolve())
        for label in PACKAGES:
            install_env(root, label)
        for filename, url in SOURCES.items():
            source = args.weights_from / Path(filename).relative_to('models') if args.weights_from else url
            provision(root, filename, source)
        # The Transkun wheel bundles its own checkpoint; keep the exact files used by duet.audio.
        packaged = root / 'envs/duet/lib/python3.11/site-packages/transkun/pretrained'
        for name in ('2.0.pt', '2.0.conf'):
            provision(root, f'models/transkun-v2/{name}', packaged / name)
        preflight(root, verify=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'安装未完成：{exc}\n')
    print(f'本地部署就绪：{root}')


if __name__ == '__main__':
    main()
