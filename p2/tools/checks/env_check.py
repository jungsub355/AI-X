"""p2 가상환경에 노트북 실행용 패키지(jupyter_client, nbformat, nbclient)와 scipy.spatial이 있는지 확인한다."""
import importlib
import sys

sys.stdout.reconfigure(encoding='utf-8')
for name in ['jupyter_client', 'nbformat', 'nbclient', 'ipykernel', 'scipy.spatial', 'PIL']:
    try:
        mod = importlib.import_module(name)
        print(f'{name} : 있음 {getattr(mod, "__version__", "")}')
    except ImportError as e:
        print(f'{name} : 없음 ({e})')
