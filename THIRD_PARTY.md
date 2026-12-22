# 第三方代码与模型

本仓库的 [MITNC-1.0](LICENSE) 仅覆盖原创技能、脚本、示例和文档，许可文本来自 [the-shop/mitnc](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/LICENSE)。下列软件及权重由用户部署时从上游取得，分别遵循原许可。仓库不附带第三方权重、录音或曲谱。

- **DuET** — Wei Zeng、Ye Wang 与 DuET contributors。[推理代码](https://github.com/wei-zeng98/DuET/tree/ba5a21466fba4c70c60e851cff65ae47c96de963)为 MIT；[Wayne42/DuET epoch83 权重](https://huggingface.co/Wayne42/DuET/tree/27e1ed4d66c5e36fdc656517317ffeb65e6fc58e)为 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)，仅限非商业用途。商业使用请向权利人取得许可。参见[上游授权说明](https://github.com/wei-zeng98/DuET/blob/ba5a21466fba4c70c60e851cff65ae47c96de963/docs/LICENSING.md)。
- **Transkun v2** — Yujia Yan 等。[Transkun 2.0.1](https://pypi.org/project/transkun/2.0.1/) 软件包的代码为 MIT，安装器使用该版本随附的 `2.0.pt` 和 `2.0.conf`。权重使用条件以[上游项目](https://github.com/Yujia-Yan/Skipping-The-Frame-Level)为准。
- **High-resolution Piano Transcription with Pedals by Regressing Onsets and Offsets Times** — Qiuqiang Kong。[推理包 0.0.6](https://pypi.org/project/piano-transcription-inference/0.0.6/) 标注 MIT；[Zenodo 4034264](https://doi.org/10.5281/zenodo.4034264) 的 CRNN 检查点为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

安装器不修改模型参数。PyTorch、torchaudio 和其他依赖按各自的许可安装；FFmpeg 和 MuseScore 使用本机安装的可执行文件。使用网上资料和发布乐谱时，另行确认相关作品的授权。
