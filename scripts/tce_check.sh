#!/bin/bash
# Compiles 8 original/mutant pairs with javac -g:none, compares the class files,
# and saves javap -c output so you can look at the bytecode.
# Usage: bash tce_check.sh        (override tools with JAVAC="..." JAVAP="..." if needed)
JAVAC=${JAVAC:-javac}
JAVAP=${JAVAP:-javap}
rm -rf tce_out && mkdir tce_out && cd tce_out

mk() {  # name, original body, mutant body
  mkdir -p $1/o $1/m
  printf 'public class T { public static int f(int a, int b) { %s } }\n' "$2" > $1/o/T.java
  printf 'public class T { public static int f(int a, int b) { %s } }\n' "$3" > $1/m/T.java
}
mk plus0  'return a;'                      'return a + 0;'
mk times1 'return a;'                      'return a * 1;'
mk minus0 'return a;'                      'return a - 0;'
mk ge1    'if (a > 0) return 1; return 0;' 'if (a >= 1) return 1; return 0;'
mk subneg 'return a - b;'                  'return a + -b;'
mk fold   'return 5;'                      'return 2 + 3;'
mk swap   'return a + b;'                  'return b + a;'
mk dead   'return a;'                      'int t = b * 2; return a;'

printf '%-8s %s\n' PAIR RESULT
for d in plus0 times1 minus0 ge1 subneg fold swap dead; do
  $JAVAC -g:none -d $d/oc $d/o/T.java && $JAVAC -g:none -d $d/mc $d/m/T.java || { echo "$d: COMPILE ERROR"; continue; }
  $JAVAP -c -p $d/oc/T.class > $d/original.javap
  $JAVAP -c -p $d/mc/T.class > $d/mutant.javap
  if cmp -s $d/oc/T.class $d/mc/T.class; then r=IDENTICAL; else r=DIFFERENT; fi
  printf '%-8s %s\n' $d $r
done
echo "bytecode listings: tce_out/<pair>/original.javap and mutant.javap"
