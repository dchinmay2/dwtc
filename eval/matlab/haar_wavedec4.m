function [ca4, ca4_v, cd4, cd4_v, cd3, cd3_v, cd2, cd2_v, cd1, cd1_v] = haar_wavedec4(x, x_valid)
%HAAR_WAVEDEC4 Streaming 4-level Haar DWT, one sample per call, for HDL Coder.
%   This is the MATLAB baseline for the dwtc comparison. It computes the same
%   integers as dwtc's midterm template (dwtc.haar.model, frac_bits = 15):
%   each level forms (a + b) and (a - b), multiplies by round(2^15/sqrt(2)),
%   and rounds half up. x is a signed 16-bit fi; outputs are full-width fi.
%#codegen
F = 15;
C = fi(23170, 1, 16, 0);
R = fi(2^(F-1), 1, 16, 0);

persistent cnt h1 h2 h3 h4
if isempty(cnt)
    cnt = uint8(0);
    h1 = fi(0, 1, 16, 0); h2 = fi(0, 1, 17, 0);
    h3 = fi(0, 1, 18, 0); h4 = fi(0, 1, 19, 0);
end

ca4 = fi(0, 1, 20, 0); cd4 = fi(0, 1, 20, 0); cd3 = fi(0, 1, 19, 0);
cd2 = fi(0, 1, 18, 0); cd1 = fi(0, 1, 17, 0);
ca4_v = false; cd4_v = false; cd3_v = false; cd2_v = false; cd1_v = false;

if x_valid
    c = cnt;
    % Level 1
    if bitand(c, uint8(1)) == 0
        h1(:) = x;
    else
        lo1 = fi(bitsra(fi((h1 + x) * C + R, 1, 34, 0), F), 1, 17, 0);
        cd1(:) = bitsra(fi((h1 - x) * C + R, 1, 34, 0), F);
        cd1_v = true;
        % Level 2
        if bitand(c, uint8(2)) == 0
            h2(:) = lo1;
        else
            lo2 = fi(bitsra(fi((h2 + lo1) * C + R, 1, 35, 0), F), 1, 18, 0);
            cd2(:) = bitsra(fi((h2 - lo1) * C + R, 1, 35, 0), F);
            cd2_v = true;
            % Level 3
            if bitand(c, uint8(4)) == 0
                h3(:) = lo2;
            else
                lo3 = fi(bitsra(fi((h3 + lo2) * C + R, 1, 36, 0), F), 1, 19, 0);
                cd3(:) = bitsra(fi((h3 - lo2) * C + R, 1, 36, 0), F);
                cd3_v = true;
                % Level 4
                if bitand(c, uint8(8)) == 0
                    h4(:) = lo3;
                else
                    ca4(:) = bitsra(fi((h4 + lo3) * C + R, 1, 37, 0), F);
                    cd4(:) = bitsra(fi((h4 - lo3) * C + R, 1, 37, 0), F);
                    ca4_v = true; cd4_v = true;
                end
            end
        end
    end
    cnt = bitand(cnt + uint8(1), uint8(15));
end
end
