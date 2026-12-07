#!/bin/sh
# 把 Lemo-Opuscar 的三层依赖 + 大文件资产一次装完（playwright headless shell 已手动装好，跳过它的下载）
# 用法: sh /d/dsh/dy/engine/lemo_setup.sh
set -e
cd ~/lemo-opuscar
export PATH=/d/dsh/dy/bin:$PATH

echo "== 1/4 venv (python 3.12)"
[ -x .venv/Scripts/python.exe ] || uv venv --quiet --python 3.12 .venv

echo "== 2/4 pip core + voice + music"
uv pip install --python .venv/Scripts/python.exe -r requirements.txt -r requirements-voice.txt -r requirements-music.txt

# tools/fetch.sh 和不少脚本找的是 .venv/bin/python（unix 布局），Windows 的 venv 在 Scripts/ 下，补个包装
mkdir -p .venv/bin
printf '#!/bin/sh\nexec "$(dirname "$0")/../Scripts/python.exe" -X utf8 "$@"\n' > .venv/bin/python
chmod +x .venv/bin/python

echo "== 3/4 自检导入"
.venv/bin/python -c "import numpy,scipy,soundfile,soxr,PIL,fontTools;print('core ok')"
.venv/bin/python -c "import numba;print('music ok')"
.venv/bin/python -c "import kokoro_onnx,edge_tts,faster_whisper,av;print('voice ok, av',av.__version__)"

echo "== 4/4 大文件（Kokoro 模型 354MB + 五套采样库 1.4GB，走 7897 代理）"
export https_proxy=http://127.0.0.1:7897 http_proxy=http://127.0.0.1:7897
sh tools/fetch.sh voice
sh tools/fetch.sh instruments all

echo LEMO-SETUP-DONE
