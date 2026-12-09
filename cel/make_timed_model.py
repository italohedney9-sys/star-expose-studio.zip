"""Expose Kokoro's internal per-phoneme duration tensor as an output named 'duration'.
Run once after setup.sh:  python3 cel/make_timed_model.py   -> ~/tts/kokoro-v1.0-timed.onnx
kokoro-onnx then returns real phoneme timings from create_timed(), which build_cel.py uses for caption sync."""
import onnx, os
from onnx import helper, TensorProto
d = os.environ.get('TTS_DIR', os.path.expanduser('~/tts'))
m = onnx.load(f'{d}/kokoro-v1.0.onnx'); g = m.graph
g.node.append(helper.make_node('Identity', ['/encoder/Clip_output_0'], ['duration'], name='dur_out'))
g.output.append(helper.make_tensor_value_info('duration', TensorProto.FLOAT, None))
onnx.save(m, f'{d}/kokoro-v1.0-timed.onnx'); print('saved', f'{d}/kokoro-v1.0-timed.onnx')
