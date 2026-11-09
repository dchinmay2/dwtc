% Generate Verilog from haar_wavedec4.m with HDL Coder (needs MATLAB Coder,
% Fixed-Point Designer and HDL Coder). Output lands in codegen/haar_wavedec4/hdlsrc/.
% Then, from the repository root:
%   uv run python eval/synth.py eval/matlab/codegen/haar_wavedec4/hdlsrc/*.v --top haar_wavedec4
check_golden;
cfg = coder.config('hdl');
cfg.TargetLanguage = 'Verilog';
cfg.GenerateHDLTestBench = false;
cfg.ResetType = 'Synchronous';
codegen -config cfg haar_wavedec4 -args {fi(0, 1, 16, 0), false} -report
