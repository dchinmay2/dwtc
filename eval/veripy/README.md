# VeriPy baseline

`haar16.py` writes the same 4-level Haar transform in VeriPy's unrolled flow
(a 16-sample block, 32-bit Q16.16 fixed point). The tool comes from the
authors' repository, RainChinChao/RainChinChao-VeriPy_Tool_Comprehensive.

To regenerate `top.v`, unzip `VeriPy_UnrolledEnv.zip` from that repository
and run the script from an empty folder with the tool on the path:

    PYTHONPATH=<env>/Unrolled/Without_Control_Nested_Updater python3 haar16.py

To synthesize it with the same flow as the other designs, include the
operator modules from `<env>/Unrolled/Examples/VerilogFiles/Without_pipeline_fundamental_functions`:

    python eval/synth.py top.v $D/Add_always.v $D/Addition.v $D/Subtraction_always.v \
        $D/Subtraction.v $D/mul_always.v $D/mul.v $D/complementary.v --top top

Result with yosys 0.33 synth_xilinx: 17487 LUT / 1980 FF without DSP slices,
and 5580 LUT / 1980 FF / 60 DSP with them. The block design has 16 times the
throughput of the streaming designs and twice the word width, so the raw
numbers are an upper bound on the gap. VeriPy's output was synthesized, not simulated.
