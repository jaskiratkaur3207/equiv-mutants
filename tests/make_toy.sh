#!/bin/bash
# Builds a 4-mutant toy example and pairs.csv in tests/toy/. Run from the repo root.
mkdir -p tests/toy/orig tests/toy/m1 tests/toy/m2 tests/toy/m3 tests/toy/m4
cat > tests/toy/orig/Calc.java <<'JAVA'
public class Calc {
    public static int sub(int a, int b) { return a - b; }
    public static int pos(int x) { if (x > 0) return 1; return 0; }
}
JAVA
sed 's/return a - b;/return a + -b;/' tests/toy/orig/Calc.java > tests/toy/m1/Calc.java
sed 's/return a - b;/return a + b;/'  tests/toy/orig/Calc.java > tests/toy/m2/Calc.java
sed 's/x > 0/x >= 1/' tests/toy/orig/Calc.java > tests/toy/m3/Calc.java
sed 's/x > 0/x >= 0/' tests/toy/orig/Calc.java > tests/toy/m4/Calc.java
cat > tests/toy/pairs.csv <<'CSV'
id,orig_path,mut_path,is_equivalent,operator
m1,tests/toy/orig/Calc.java,tests/toy/m1/Calc.java,1,AOR
m2,tests/toy/orig/Calc.java,tests/toy/m2/Calc.java,0,AOR
m3,tests/toy/orig/Calc.java,tests/toy/m3/Calc.java,1,ROR
m4,tests/toy/orig/Calc.java,tests/toy/m4/Calc.java,0,ROR
CSV
echo "toy example written to tests/toy/"
