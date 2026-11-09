% Check haar_wavedec4.m against dwtc's model before generating HDL.
% Run from this folder after `python make_golden.py` has written golden/.
clear haar_wavedec4
x = readmatrix(fullfile('golden', 'in.csv'));
bands = {'ca4', 'cd4', 'cd3', 'cd2', 'cd1'};
got = struct('ca4', [], 'cd4', [], 'cd3', [], 'cd2', [], 'cd1', []);
for i = 1:numel(x)
    [ca4, ca4_v, cd4, cd4_v, cd3, cd3_v, cd2, cd2_v, cd1, cd1_v] = ...
        haar_wavedec4(fi(x(i), 1, 16, 0), true);
    v = {ca4_v, cd4_v, cd3_v, cd2_v, cd1_v};
    d = {ca4, cd4, cd3, cd2, cd1};
    for b = 1:5
        if v{b}, got.(bands{b})(end+1) = double(d{b}); end
    end
end
ok = true;
for b = 1:5
    want = readmatrix(fullfile('golden', [bands{b} '.csv']))';
    if ~isequal(got.(bands{b}), want)
        fprintf('MISMATCH in %s\n', bands{b}); ok = false;
    end
end
if ok, disp('haar_wavedec4.m matches dwtc model'); end
