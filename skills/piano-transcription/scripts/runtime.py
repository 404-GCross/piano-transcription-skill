"""Offline CPU inference for piano-transcription. Results are drafts for review."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


SCRIPT = Path(__file__).resolve()
BYTE = 'models/bytedance/note_F1=0.9677_pedal_F1=0.9186.pth'
HASHES = {
    BYTE: 'c3fa9730725bf4a762f1c14bc80cd5986eacda01b026f5a4a2525cd607876141',
    'models/transkun-v2/2.0.pt': '50a80010effc2a59ffcd068a95cd2b29bd7f23a27a3515bc3ccd209c89a3d44c',
    'models/transkun-v2/2.0.conf': 'd3d989214eb148230ee5df476d994dcde6af595904d3f968f1221d2e3bea5ac6',
    'models/duet/config.json': '0ac449b9d9f7be4c689e9d4f85282aa97d3a0e2f31cd87de66cadf533acc5abc',
    'models/duet/model.safetensors': '89e07104358ca55ed3c8048c3d83b224c28e4ee0aa59e76a0ab0a9189ad114e0',
}


def location(project):
    # All clients use the same workspace config. Fall back for existing installations.
    config = project / 'piano-runtime.json'
    if not config.exists():
        config = project / '.opencode/piano-runtime.json'
    if config.exists() and not config.is_file():
        raise ValueError(f'配置路径不是文件：{config}')
    settings = json.loads(config.read_text(encoding='utf-8')) if config.is_file() else {}
    if not isinstance(settings, dict):
        raise ValueError('piano-runtime.json 必须是 JSON 对象')
    path = settings.get('runtime_root', '.pianotrans')
    if not isinstance(path, str) or not path.strip():
        raise ValueError('runtime_root 需要填写目录路径')
    root = (project / Path(path).expanduser()).resolve()
    if project.is_relative_to(root):
        raise ValueError('请使用专门的运行目录，不要使用项目根目录或其父目录')
    return root


def project_audio(project, root, path):
    audio = (project / path).resolve()
    if not audio.is_relative_to(project) or not audio.is_file() or audio.is_relative_to(root):
        raise ValueError('请先按技能的音源规则将曲目录音放在项目内')
    return audio


def environment():
    return {**os.environ, 'HF_HUB_OFFLINE': '1', 'PIP_NO_INDEX': '1',
            'OMP_NUM_THREADS': '2', 'OPENBLAS_NUM_THREADS': '1', 'MKL_NUM_THREADS': '2'}


def run_worker(root, env_name, mode, *args):
    subprocess.run([str(root / 'envs' / env_name / 'bin/python'), '-I', str(SCRIPT),
                    '_worker', mode, str(root), *map(str, args)], check=True, env=environment())


def verify_file(path, expected):
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
            raise ValueError(f'文件校验失败：{path}')


def preflight(root, verify):
    files = [*HASHES, 'envs/bytedance/bin/python', 'envs/duet/bin/python']
    missing = [str(root / f) for f in files if not (root / f).is_file()]
    if not shutil.which('ffmpeg'):
        missing.append('FFmpeg（PATH）')
    if missing:
        raise ValueError('缺少：\n' + '\n'.join(missing))
    if (root / BYTE).stat().st_size < 160_000_000:
        raise ValueError('ByteDance 权重不完整；不调用上游自动下载入口')
    if verify:
        for filename, digest in HASHES.items():
            verify_file(root / filename, digest)
    run_worker(root, 'bytedance', 'check-byte')
    run_worker(root, 'duet', 'check-duet')


def worker(mode, root, *args):
    from importlib import metadata, resources
    root = Path(root)
    import torch
    torch.set_num_threads(2)
    if mode in ('byte', 'check-byte'):
        import numpy as np
        from piano_transcription_inference import PianoTranscription
        if mode == 'check-byte':
            print('ByteDance:', metadata.version('piano-transcription-inference'), 'torch', torch.__version__)
            return
        audio, work = map(Path, args)
        # This upstream constructor otherwise offers to download a missing / truncated checkpoint.
        verify_file(root / BYTE, HASHES[BYTE])
        waveform = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(audio),
                                            '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'])
        model = PianoTranscription(device='cpu', checkpoint_path=str(root / BYTE))
        result = model.transcribe(np.frombuffer(waveform, dtype='<f4'), str(work / 'bytedance-performance.mid'))
        outputs = result['output_dict']
        np.savez_compressed(work / 'bytedance-activations.npz', **{
            k: outputs[k].astype('float16') for k in ('reg_onset_output', 'frame_output')})
        return
    import moduleconf, torchaudio  # Check the Transkun frontend dependencies too.
    from duet import DuET
    from duet.audio import audio_to_midi
    if metadata.version('transkun') != '2.0.1':
        raise ValueError('需要官方 Transkun 2.0.1（v2 权重）')
    for name in ('2.0.pt', '2.0.conf'):
        packaged = Path(str(resources.files('transkun.pretrained') / name))
        canonical = root / 'models/transkun-v2' / name
        if not packaged.samefile(canonical):
            verify_file(packaged, HASHES[f'models/transkun-v2/{name}'])
    if mode == 'check-duet':
        print('Transkun:', metadata.version('transkun'), 'DuET:', metadata.version('duet-score'),
              'torch', torch.__version__)
        return
    audio, work = map(Path, args[:2]); title = args[2]
    if mode == 'duet':
        audio_to_midi(audio, work / 'transkun-performance.mid', device='cpu')
    model = DuET.from_pretrained(root / 'models/duet', device='cpu', local_files_only=True)
    if mode == 'duet':
        model.transcribe(work / 'transkun-performance.mid', work / 'duet-draft', title=title)
    elif mode == 'control':
        model.transcribe(work / 'bytedance-performance.mid', work / 'duet-byte-control', title=title)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path.cwd(), help='音频项目根目录，默认为当前目录')
    subs = parser.add_subparsers(dest='command', required=True)
    check = subs.add_parser('check', help='检查本地部署，不安装或下载')
    check.add_argument('--verify', action='store_true', help='同时校验所有模型文件 SHA-256')
    hybrid = subs.add_parser('hybrid', help='以 Transkun → DuET 生成主谱底稿，并用 ByteDance 独立听音')
    hybrid.add_argument('audio', type=Path, help='项目相对路径或项目内绝对路径')
    hybrid.add_argument('--control', action='store_true', help='额外把 ByteDance MIDI 送入 DuET')
    hybrid.add_argument('--preview-seconds', type=float, help='仅验证开头片段；缺省处理整曲')
    args = parser.parse_args()
    try:
        project = args.project.expanduser().resolve(strict=True)
        root = location(project)
        preflight(root, args.command == 'hybrid' or args.verify)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'{exc}\n部署未就绪。请用户选择：自行部署、由助手部署到项目 .pianotrans/，或由助手部署到指定目录。\n')
    if args.command == 'check':
        print(f'本地部署就绪：{root}')
        return
    try:
        audio = project_audio(project, root, args.audio)
    except ValueError as exc:
        parser.error(str(exc))
    if args.preview_seconds is not None and not 0 < args.preview_seconds < float('inf'):
        parser.error('--preview-seconds 必须是正数')
    work = Path(tempfile.mkdtemp(prefix='piano-hybrid-'))
    print(f'工作目录：{work}', flush=True)
    title, source = audio.stem, audio
    if args.preview_seconds is not None:
        source = work / 'preview.wav'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(audio), '-t', str(args.preview_seconds),
                        '-map', '0:a:0', '-c:a', 'pcm_s16le', str(source)], check=True)
    run_worker(root, 'duet', 'duet', source, work, title)
    run_worker(root, 'bytedance', 'byte', source, work)
    if args.control:
        run_worker(root, 'duet', 'control', source, work, title)
    print(f'混合推理完成；主谱底稿：{work}/duet-draft/score.musicxml（待按原录音校订）')


if __name__ == '__main__':
    if sys.argv[1:2] == ['_worker']:
        worker(*sys.argv[2:])
    else:
        main()
