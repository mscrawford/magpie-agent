# Fixture for build_liveness gate detection — structural test only, never run.
# Each calcOutput token's expected gate chain is asserted by test_gate_detection.py.
fullGateSample <- function(mode = "c", dev = NULL) {
  a <- calcOutput("Ungated")
  if (mode == "n") {
    b <- calcOutput("SimpleEq")
  } else if (mode == "h" || mode == "w" || mode == "s") {
    cc <- calcOutput("CompoundOr")
  } else if (mode %in% c("combined", "merged")) {
    dd <- calcOutput("MembershipIn")
  } else {
    ee <- calcOutput("ElseBranch")
  }
  if (dev == "+special") {
    if (mode == "n") {
      ff <- calcOutput("Nested")
    }
  }
  if (mode == "n") { gg <- calcOutput("SameLineIf") } else { hh <- calcOutput("SameLineElse") }
  if (my.param == "v") {
    ii <- calcOutput("DottedParam")
  }
  note <- "trap: if (trap == \"x\") { brace in a string"
  # trap: if (trap == "y") { brace in a comment
  zz <- calcOutput("AfterTraps")
}
