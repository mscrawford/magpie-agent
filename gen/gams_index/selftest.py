"""gams_index.selftest - synthesized-known-bug fixtures + real-tree positive controls.

Rule: a generator that has never been shown the bug it was built to catch proves nothing by
running clean. Every audit finding that changed a
parser has a fixture line here that reproduces it, with a positive control (must be found) and a
negative control (must not). Two suites: the PORTABLE one (fixtures only; must pass anywhere) and the
PINNED one (facts the audit verified on MAgPIE 2c02843ec; it refuses to run on any other commit and
says so, because a skipped check is not a passed check).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

from gams_index import build as builder
from gams_index import ondemand
from gams_index import regen, switches
from gams_index import sets


def _w(root: Path, relpath: str, text: str) -> None:
    p = root / relpath
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def write_fixture(root: Path) -> None:
    _w(root, "main.gms",
       '$setglobal c_timesteps coup2110\n'
       '$batinclude "./modules/include.gms" sets\n'
       '$batinclude "./modules/include.gms" declarations\n'
       '$batinclude "./modules/include.gms" input\n'
       '$batinclude "./modules/include.gms" equations\n'
       'display "%c_timesteps%";\n'
       '$include "./core/calculations.gms"\n')
    _w(root, "core/calculations.gms",
       '* nl_fix is mentioned in this column-0 comment only\n'
       '$batinclude "./modules/include.gms" start\n'
       '$batinclude "./modules/include.gms" preloop\n'
       'display "loop (t, a string is not a block";\n'
       'loop (i$(ord(i) = 1),\n'
       '$batinclude "./modules/include.gms" scaling\n'
       ');\n'
       '$if set c_never loop (t,\n'
       'loop (t$(ord(t) > min(0, 1)),\n'
       '  ct(t) = yes$(sum(i, 1) > 0);\n'
       '$batinclude "./modules/include.gms" presolve\n'
       '  while(sx = 0,\n'
       '* while (commented, not a block\n'
       '$batinclude "./modules/include.gms" solve\n'
       '  );\n'
       '$batinclude "./modules/include.gms" postsolve\n'
       ');\n')
    _w(root, "core/sets.gms",
       "sets\n"
       " j cells / c1*c3 /\n"
       " i regions / A, B /\n"
       " cell(i,j) cells per region / A . (c1*c2), B . c3 /\n"
       " dyn2(j) dynamic subset\n"
       " kncs14(kall14) a second active definition: labels in another case only (fix-audit LOW-6) / A3, a4 /\n"
       ";\n"
       "alias(j,j2);\n"
       "dyn2(j) = yes;\n")
    _w(root, "core/declarations.gms", "parameters\n pm_x(j) x (1)\n;\n")
    _w(root, "core/macros.gms", "$macro m_cap(x) min(x,5)\n")
    _w(root, "config/default.cfg",
       'cfg$input <- c(regional = "rev1.2_reg.tgz",\n'
       '               cellular = "rev1.2_cell.tgz")\n'
       '# ***--- 14_yields ---***\n'
       '# * (real_old_mar19): a realization that no longer exists (A12 positive)\n'
       '# * (nlp_old_jan20): an existing realization of another module (A12 near miss)\n'
       'cfg$gms$yields <- "real_a"\n'
       '\n'
       '# yield switches for both keys in this group; s14_grouped_b options: 1 = linear, 2 = sigmoid\n'
       'cfg$gms$s14_yld_past_switch <- 0     # def = 0\n'
       'cfg$gms$s14_grouped_b <- 2\n'
       '\n'
       'cfg$gms$c14_after <- "SSP2"\n'
       '# * options: SSP1, SSP2, SSP5\n'
       '\n'
       'cfg$gms$c14_eq_key = "none"\n'
       'cfg$gms$s14_dead_key <- 1            # DEAD: no GAMS counterpart\n'
       'c14_bare_line <- "actual"            # prefix-less: never reaches GAMS\n'
       '# cfg$gms$s14_commented <- 9\n'
       'cfg$gms$c_timesteps <- "coup2110"\n'
       '# * ("opt_a"): the default\n'
       '# * ("ghost_opt"): documented but NOT a member of the set\n'
       'cfg$gms$c14_scen <- "opt_a"\n'
       'cfg$gms$c14_guarded <- "not_a_member"\n'
       'cfg$gms$c14_src <- "cfgval"\n'
       '# ***--- 80_optimization ---***\n'
       '# * (nlp_x_sep19): a September-suffixed name that names no realization (A12 positive)\n'
       'cfg$gms$optimization <- "nlp_x"\n'
       'cfg$title <- "run_old_may18"   # the run title (A12 near miss: that token is code, not comment)\n'
       'cfg$recalc_npi_ndc <- "ifneeded"    # def = ifneeded\n'
       'cfg$path_to_report_bioenergy <- NA\n'                                                     # line 30
       'cfg$path_to_report_ghgprices <- NA  # coupling only\n')                                   # line 31
    _w(root, "modules/14_yields/module.gms",
       "*' @title Yields\n"
       "*' @description Test module description.\n"
       '$Ifi "%yields%" == "real_a" $include "./modules/14_yields/real_a/realization.gms"\n'
       '$Ifi "%yields%" == "real_b" $include "./modules/14_yields/real_b/realization.gms"\n')
    _w(root, "modules/14_yields/real_a/realization.gms",
       "*' @description Test realization description.\n"
       '$Ifi "%phase%" == "sets" $include "./modules/14_yields/real_a/sets.gms"\n'
       '$Ifi "%phase%" == "declarations" $include "./modules/14_yields/real_a/declarations.gms"\n'
       '$Ifi "%phase%" == "input" $include "./modules/14_yields/real_a/input.gms"\n'
       '$Ifi "%phase%" == "equations" $include "./modules/14_yields/real_a/equations.gms"\n'
       '$Ifi "%phase%" == "preloop" $include "./modules/14_yields/real_a/preloop.gms"\n'
       '$Ifi "%phase%" == "presolve" $include "./modules/14_yields/real_a/presolve.gms"\n'
       '$Ifi "%phase%" == "nl_fix" $include "./modules/14_yields/real_a/nl_fix.gms"\n')
    _w(root, "modules/14_yields/real_a/sets.gms",
       "sets\n kcr crops / tece /\n scen14 scenarios / opt_a, opt_b /\n unused14 never referenced / u1, u2 /\n"
       ' clim14 climates / Aw "Tropical savanna, wet", Bs "Steppe, dry" /\n'
       ' kall14 parent / a1, a2, a3, a4 /\n'
       ' kpr14(kall14) gap and overlap (A14 positive) / a1, a2 /\n'
       ' knpr14(kall14) gap and overlap (A14 positive) / a2, a3 /\n'
       ' k_trade14(kall14) exact partition (A14 near miss) / a1, a2 /\n'
       ' k_notrade14(kall14) exact partition (A14 near miss) / a3, a4 /\n'
       ' kx14(kall14) negation name but another parent (not a pair) / a1 /\n'
       ' knx14(j) negation name but another parent (not a pair) / c1 /\n'
       ' kpl14(kall14) case-variant pair (A14 positive: GAMS is case-insensitive) / a1, a2 /\n'
       ' kNotpl14(Kall14) case-variant pair with an upper-case domain / a3, a4 /\n'
       ' nox14(kall14) pair reachable from two insertion points (listed once) / a1 /\n'
       ' nonox14(kall14) pair reachable from two insertion points (listed once) / a2, a3 /\n'
       ' kfe14(kall14) `not` pair over an alias of the parent / a1, a2, a3 /\n'
       ' knotfe14(kall14_2) `not` pair over an alias of the parent / a3 /\n'
       ' Kallm14 mixed-case parent name (displayed as declared) / m1, m2 /\n'
       ' kmx14(Kallm14) pair under a mixed-case parent / m1 /\n'
       ' knmx14(Kallm14) pair under a mixed-case parent / m2 /\n'
       ' kcs14(kall14) member labels differ in case only (fix-audit LOW-6) / A1, a2 /\n'
       ' kncs14(kall14) member labels differ in case only / a3, A4 /\n'
       ' kallc14 parent with mixed-case labels / Wa, Wb, Wc, Wd /\n'
       ' kcm14(kallc14) labels in another case and one real outsider / wA, WB, Zz9 /\n'
       ' kncm14(kallc14) labels in another case / wb, wc /\n;\n'
       'alias(kall14, kall14_2);\n')
    _w(root, "modules/14_yields/real_a/declarations.gms",
       "variables\n vm_yld(j) Yield (t per ha)\n;\n"
       "parameters\n p14_area(j,kcr) Crop area (mio. ha)\n;\n"
       "equations\n q14_yield(j) Yield (t per ha)\n q14_cap(j) Cap\n;\n")
    _w(root, "modules/14_yields/real_a/input.gms",
       '$setglobal c14_after  SSP2\n'
       '$setglobal c14_eq_key  none\n'
       '$setglobal c14_scen  opt_a\n'
       '* options: opt_a, opt_b\n'
       '$setglobal c14_guarded  not_a_member\n'
       'scalars\n'
       ' s14_yld_past_switch  Switch for pasture yields (1) / 0 /\n'
       ' s14_grouped_b        Second switch (1) / 2 /\n'
       ' s14_nokey            Switch with no cfg key (1) / 3 /\n'
       ';\n'
       'parameter f14_yields(j,c14) Yields (t per ha);\n'
       'parameter f14_scen(j,scen14) Scenario data (1);\n'
       'parameter f14_g(j,scen14) Guarded data (1);\n'
       '$setglobal c14_src  fileval\n'
       '* --- input_columns fixture: one block per status ---\n'
       'table f14_x(j,scen14) Header lacks opt_b and carries extra_col (1)\n'
       '$ondelim\n$include "./modules/14_yields/input/f14_x.cs3"\n$offdelim\n;\n'
       'table f14_xb(j,scen14) Guard false at cfg value - must be skipped (1)\n'
       '$ondelim\n$if "%c14_scen%" == "opt_b" $include "./modules/14_yields/input/f14_x_optb.cs3"\n$offdelim\n;\n'
       'table f14_prec(j,scen14) input.gms says fileval but default.cfg says cfgval - cfg wins (1)\n'
       '$ondelim\n$Ifi "%c14_src%" == "fileval" $include "./modules/14_yields/input/f14_prec.cs3"\n$offdelim\n;\n'
       'table f14_gone(j,scen14) Hard include of a missing file (1)\n'
       '$ondelim\n$include "./modules/14_yields/input/f14_gone.cs3"\n$offdelim\n;\n'
       'table f14_maybe(j,scen14) Exist-guarded include of a missing file (1)\n'
       '$ondelim\n$if exist "./modules/14_yields/input/f14_maybe.cs3" $include "./modules/14_yields/input/f14_maybe.cs3"\n$offdelim\n;\n'
       'table f14_pol(j,scen14) File on the regeneration list (1)\n'
       '$ondelim\n$include "./modules/14_yields/input/npi_ndc_aff_pol.cs3"\n$offdelim\n;\n'
       'table f14_ok(j,scen14) Clean table - negative control (1)\n'
       '$ondelim\n$include "./modules/14_yields/input/f14_ok.cs3"\n$offdelim\n;\n'
       'parameter f14_list(j) List-form file - no header (1)\n'
       '/\n$ondelim\n$include "./modules/14_yields/input/f14_list.cs4"\n$offdelim\n/;\n')
    _w(root, "modules/14_yields/input/f14_x.cs3", "* description: fixture\ndummy,opt_a,extra_col\nc1,1,2\n")
    _w(root, "modules/14_yields/input/f14_x_optb.cs3", "* skipped: header is wrong on purpose\ndummy,zzz\nc1,1\n")
    _w(root, "modules/14_yields/input/f14_prec.cs3", "* skipped at the cfg value: header wrong on purpose\ndummy,zzz\nc1,1\n")
    _w(root, "modules/14_yields/input/npi_ndc_aff_pol.cs3", "* description: Dummy file\ndummy,opt_a\nc1,0\n")
    _w(root, "modules/14_yields/input/f14_ok.cs3", "* description: clean\nt_all,opt_a,OPT_B\nc1,1,1\n")
    _w(root, "modules/14_yields/input/f14_list.cs4", "c1,1\nc2,2\n")
    _w(root, "modules/14_yields/real_a/equations.gms",
       "* s14_yld_past_switch mentioned in a column-0 comment - NOT a read\n"
       "$ontext\n"
       "s14_yld_past_switch inside an ontext block - NOT a read\n"
       "$offtext\n"
       "q14_yield(j2) .. vm_yld(j2) =e= 1\n"
       "   * (1 + s14_yld_past_switch*(pm_x(j2)-1))\n"
       '   * f14_yields(j2,"%c14_after%");\n'
       "\n"
       "*' The cap equation, documented in goxygen style.\n"
       "q14_cap(j2)$(pm_x(j2) > 0) .. vm_yld(j2) =l= m_cap(pm_x(j2)) * 2;\n")
    _w(root, "modules/14_yields/real_a/preloop.gms",
       "pm_x(j) = s14_grouped_b + sum(cell(i,j), 1);\n"
       "if (s14_grouped_b = 1,\n pm_x(j) = 1;\nelseif s14_grouped_b = 2,\n pm_x(j) = 2;\nelseif s14_grouped_b = 3,\n pm_x(j) = 3;\n);\n"
       'pm_x(j) = f14_scen(j,"%c14_scen%");\n'
       '$ifthen "%c14_guarded%" == "not_a_member"\n'
       "pm_x(j) = 0;\n"
       "$else\n"
       'pm_x(j) = f14_g(j,"%c14_guarded%");\n'
       "$endif\n"
       "pm_x(j) = sum(kpr14, 1) + sum(knpr14, 1) + sum(k_trade14, 1) + sum(k_notrade14, 1) + sum(kx14, 1) + sum(knx14, 1)"
       " + sum(kpl14, 1) + sum(kNotpl14, 1) + sum(nox14, 1) + sum(nonox14, 1) + sum(kfe14, 1) + sum(knotfe14, 1)"
       " + sum(kmx14, 1) + sum(knmx14, 1) + sum(kcs14, 1) + sum(kncs14, 1) + sum(kcm14, 1) + sum(kncm14, 1);\n")
    _w(root, "modules/14_yields/real_a/presolve.gms",
       "*' @description A presolve block described in goxygen style, closed by a bare @stop.\n"
       "*' @stop\n"
       "*' @code\n"
       "pm_x(j) = pm_x(j);\n"
       "*' @code\n"
       "pm_x(j) = pm_x(j) + 0;\n"
       "*' @stop\n"
       'vm_yld.up(j,"tece")$(ord(j) = 1) = 10;\n'
       "pm_x(j) = vm_yld.l(j);\n"
       "ac_est2(j) = yes$(ord(j) > 1);\n"
       '$include "./modules/14_yields/real_a/exomacro.gms"\n'
       "pm_x(j)$(m_year(t) = 2020) = 1;\n"                       # A15 positive
       "pm_x(j)$(m_year(t2) eq sm_fix_SSP2 AND pm_x(j) > 0) = 2;\n"  # A15 positive, `eq`
       "pm_x(j)$(m_year(t) >= 2020) = 3;\n"                      # A15 near miss
       "pm_x(j)$(m_year(t) <> 1995) = 4;\n"                      # A15 near miss
       "* pm_x(j)$(m_year(t) = 2050) = 5;\n"                     # A15 near miss: comment
       "if (s14_nokey = 9,\n"
       '  abort "planted abort in an if block", pm_x;\n'        # A16 positive
       ");\n"
       'abort$(card(j) = 0) "planted conditional abort";\n'     # A16 positive
       '* abort "commented out";\n'                             # A16 near miss
       'display "do not abort";\n'                              # A16 near miss
       '$if not set c14_x $abort "compile-time abort"\n'
       "repeat(\n"                                                # 24
       '  abort$(s14_nokey < 0) "planted abort, first statement of a repeat";\n'  # 25 A16 positive (MEDIUM-3)
       "  pm_x(j) = pm_x(j);\n"                                  # 26
       "until (card(j) > 0));\n"                                 # 27
       "pm_x(j)$(M_YEAR(t) EQ 2030) = 6;\n"                      # 28 A15 positive: upper-case M_YEAR and EQ
       "pm_x(j)$(m_year(t) =e= 2030) = 7;\n"                     # 29 A15 near miss: `=e=` is not a test
       "if (s14_nokey = 8,\n"                                    # 30
       '  Abort "planted upper-case Abort";\n'                   # 31 A16 positive: GAMS is case-insensitive
       ");\n"                                                    # 32
       'abort.noError "planted mixed-case noerror";\n'           # 33 A16 positive: noerror, message, no display
       "pm_year(t) = 2020;\n"                                    # 34 A15 near miss: a longer name ending in m_year(
       "pm_x(j)$(m_year(t_all) = m_year(t)) = 8;\n"              # 35 A15 set-mapping: m_year( on the right
       "pm_x(j)$(m_year(t) = (j2)) = 9;\n"                       # 36 A15 set-mapping: a bare set index (an alias)
       "if (s14_nokey < -3,\n"                                   # 37 a bare repeat inside an if (fix-audit LOW-2)
       "  Repeat\n"                                              # 38 (GAMS is case-insensitive)
       "    if (s14_nokey < -4,\n"                               # 39
       '      abort "planted abort, first statement of a bare repeat";\n'  # 40 A16 positive
       "    );\n"                                                # 41
       '    abort$(s14_nokey < -5) "planted abort in a bare repeat";\n'    # 42 A16 positive
       "  UNTIL s14_nokey = s14_nokey;\n"                        # 43
       '  abort "planted abort after until";\n'                  # 44 A16: guarded by the if only
       ");\n"                                                    # 45
       'pm_x(j)$(m_year(t) = m_year("y2020")) = 10;\n'           # 46 A15 value: a quoted m_year argument is one fixed year
       "pm_x(j)$(m_year(t2) = m_year( t_all )) = 11;\n"          # 47 A15 set-mapping: an unquoted identifier, spaces inside
       "pm_x(j)$(m_year(t) = 2020 and m_year(t2) = m_year(t)) = 12;\n"  # 48 A15: one value test + one set-mapping test -> item kind value
       "pm_x(j)$(m_year(t) = pm_year(t)) = 13;\n")               # 49 A15 value: `pm_year(` on the right is not an m_year call
    _w(root, "modules/14_yields/real_a/exomacro.gms", "*' Doc text in a file NOT listed in realization.gms.\n")
    _w(root, "modules/14_yields/real_a/nl_fix.gms", "vm_yld.fx(j) = s14_yld_past_switch;\n")
    _w(root, "modules/14_yields/real_b/realization.gms",
       '$Ifi "%phase%" == "input" $include "./modules/14_yields/real_b/input.gms"\n')
    _w(root, "modules/14_yields/real_b/input.gms",
       "scalars\n s14_grouped_b  Second switch (1) / 2 /\n;\n")
    _w(root, "modules/14_yields/ghost_dir/input/dummy.cs3", "* ghost\n")
    _w(root, "modules/14_yields/input/files", "* list of files\nf14_yields.cs3\n")
    _w(root, "modules/80_optimization/module.gms",
       '$Ifi "%optimization%" == "nlp_x" $include "./modules/80_optimization/nlp_x/realization.gms"\n'
       '$Ifi "%optimization%" == "lp_y" $include "./modules/80_optimization/lp_y/realization.gms"\n'
       '$Ifi "%optimization%" == "nlp_old_jan20" $include "./modules/80_optimization/nlp_old_jan20/realization.gms"\n')
    _w(root, "modules/80_optimization/nlp_old_jan20/realization.gms",
       '$Ifi "%phase%" == "solve" $include "./modules/80_optimization/nlp_old_jan20/solve.gms"\n')
    _w(root, "modules/80_optimization/nlp_old_jan20/solve.gms",
       "solve magpie using nlp minimizing vm_cost_glo;\n"
       'if (magpie.modelstat > 2, abort.noerror "planted abort in an alternative"; );\n')
    _w(root, "modules/80_optimization/nlp_x/realization.gms",
       '$Ifi "%phase%" == "solve" $include "./modules/80_optimization/nlp_x/solve.gms"\n')
    _w(root, "modules/80_optimization/nlp_x/solve.gms", "solve magpie using nlp minimizing vm_cost_glo;\n")
    _w(root, "modules/80_optimization/lp_y/realization.gms",
       '$Ifi "%phase%" == "solve" $include "./modules/80_optimization/lp_y/solve.gms"\n')
    _w(root, "modules/80_optimization/lp_y/solve.gms",
       '$batinclude "./modules/include.gms" nl_fix\n'
       "solve magpie using nlp minimizing vm_cost_glo;\n"
       '$batinclude "./modules/include.gms" nl_release\n')
    # --- runscript layer ---
    _w(root, "scripts/start/default.R", 'cfg$gms$c14_after <- "SSP1"\n')
    _w(root, "scripts/start/projects/proj_a.R",
       'source("scripts/start_functions.R")\n'
       'if(run_setting=="exp") bgp_setting="ann_bph"\n'
       'if(run_setting=="ctr") bgp_setting="nobgp"\n'
       'for(ssp in c("SSP1","SSP2")){\n'
       '  cfg <- setScenario(cfg, c(ssp, "NDC"))\n'
       '  cfg$gms$c14_after <- ssp   # loop variable\n'
       '  cfg$gms$c14_eq_key <- bgp_setting\n'
       '  cfg$input <- c(regional = "rev1.tgz",\n'
       '                 cellular = "rev1_cell.tgz")\n'
       '}\n')
    # a script below scripts/start/extra/: before 2026-10-25 the layer read only start/*.R and
    # start/projects/*.R and never saw it (the real tree's test_n.R, nitrogen = "ipcc2006_sep16")
    _w(root, "scripts/start/extra/test_x.R",
       'cfg$gms$yields="real_gone_jan20"   # A11 positive: no such realization\n'
       'cfg$gms$optimization="lp_y"       # A11 near miss: an existing alternative\n'
       'cfg$gms$yields <- yld_var          # A11 unresolved: a variable\n'
       'for (yl in c("real_b", "real_loop_gone_feb21")) {\n'
       '  cfg$gms$yields <- yl             # A11: a literal loop vector, one existing + one missing element\n'
       '}\n'
       'for (yv in yld_list) {\n'
       '  cfg$gms$yields <- yv             # A11 unresolved: a loop over a variable, shown with its vector\n'
       '}\n'
       'if (a) yld_choice <- "real_b"\n'
       'if (b) yld_choice <- "real_cond_gone_apr22"\n'
       'cfg$gms$yields <- yld_choice       # A11: a conditional value, the missing candidate second\n'
       'if (TRUE) cfg$gms$yields <- "real_if_gone_jun19"\n'                # 13 after `if (...)`: read (A11 positive)
       'x14 <- 1; cfg$gms$optimization <- "lp_y"\n'                        # 14 after `;`: read (A11 near miss)
       '{ cfg$gms$yields <- "real_brace_gone_jul19" }\n'                   # 15 after `{`, value ends at `}` (A11 positive)
       'stop("Configure it as\n'                                            # 16 a string over two lines
       "cfg$gms$yields <- 'real_str_gone_aug19' if needed; cfg$gms$yields <- 'real_str2_gone_aug19'.\")\n"  # 17 inside it: no
       "print(\"a; cfg$gms$yields <- 'real_str3_gone_aug19'\")\n"           # 18 after a `;` inside a string: no
       'cfg$gms$yields == "real_cmp_gone_aug19"\n'                         # 19 a comparison, not an assignment
       # loop scope (fix-audit MEDIUM-1): a loop vector applies only inside the loop's body
       'for (tc14 in c("real_b", "real_stale_loop_gone_jan01")) { print(tc14) }\n'  # 20
       'tc14 <- "real_a"\n'                                                # 21 reassigned after its loop
       'cfg$gms$yields <- tc14\n'                                          # 22 near miss: real_a, no loop element
       'for (yb in c("real_b", "real_oneline_loop_gone_jan01")) cfg$gms$yields <- yb\n'  # 23 positive: brace-less body
       'for (yc in c("real_b", "real_after_body_gone_jan01")) { print(yc) }; cfg$gms$yields <- yc\n'  # 24 near miss: after the `}`
       'for (yd in c("real_b", "real_after_semi_gone_jan01")) print(yd); cfg$gms$yields <- yd\n'      # 25 near miss: after the `;`
       'for (ye in c("real_b", "real_nextline_gone_jan01"))\n'             # 26
       '  cfg$gms$yields <- ye\n'                                          # 27 positive: brace-less body on the next line
       'cfg$gms$yields <- ye\n'                                            # 28 near miss: the line after a brace-less body (27)
       # one-line if/else and continuation lines (fix-audit LOW-3)
       'if (z) cfg$gms$yields <- "real_b" else cfg$gms$yields <- "real_else_gone_jan01"\n'  # 29 two assignments, cut at `else`
       'cfg$gms$yields <- if (z) "real_b" else "real_ifexpr_gone_jan01"\n'  # 30 near miss: that `else` belongs to the value
       'cfg <- setScenario(cfg, c(\n'                                       # 31
       '   "SSP2",\n'                                                       # 32
       '   "NDC")); cfg$gms$yields <- "real_after_scen_gone_jan01"\n'       # 33 after a multi-line setScenario
       'cfg$gms$optimization <- "lp_y"; cfg$gms$c14_after <- c("a",\n'     # 34
       '  "b"); cfg$gms$yields <- "real_after_value_gone_jan01"\n'          # 35 after a multi-line value
       # string tracker (fix-audit LOW-5)
       'cfg$gms$yields <- "real_semi_cut_gone_jan01"; cfg$gms$optimization <- "lp_y"\n'  # 36 the value is cut at the `;`
       'cat("a\\"b"); cfg$gms$yields <- "real_after_escape_gone_jan01"\n'  # 37 an escaped quote does not end the string
       "x14 <- 2  # don't\n"                                              # 38 an apostrophe in a comment opens no string
       'cfg$gms$yields <- "real_after_apostrophe_gone_jan01"\n')          # 39 so this line-start assignment is read
    # setScenario argument forms (audit LOW-3): named, reordered, positional scenario_config,
    # non-literal arguments
    _w(root, "scripts/start/extra/scen_forms.R",
       'cfg <- setScenario(cfg, c("SSP2", "NDC"), scenario_config = "config/projects/scenario_config_x.csv")\n'
       'for (s in c("SSP1","SSP2")) {\n'
       '  cfg=setScenario(cfg=cfg,scenario=s)\n'
       '}\n'
       'cfg<-setScenario(cfg,scenario = c(trimws(unlist(strsplit(tab[1,"mag_scen"],split="\\\\|")))))\n'
       'cfg <- setScenario(scenario_config = "config/scenario_config.csv", scenario = "X", cfg = cfg)\n'
       'cfg <- setScenario(cfg, x[[k]]$fsec, scenario_config = "config/projects/scenario_config_x.csv")\n'
       'cfg <- setScenario(cfg, "Y", "config/projects/scenario_config_x.csv")\n'
       'cfg <- gms::setScenario(cfg, c(ssp2, "NDC", paste0("a", "b")))\n'
       'cfg <- setScenario(cfg, c(s, "NDC"))\n'                            # 10 `s` after its loop (2-4): no loop vector
       "cfg <- setScenario(cfg, c('SSP2', \"NDC\"))\n")                     # 11 a single-quoted column
    _w(root, "config/scenario_config.csv",
       "f;SSP1;SSP2;NDC\n"
       "gms$c14_after;SSP1;SSP2;\n"
       "gms$s14_grouped_b;;;7\n"
       "input['regional'];;;rev_ndc.tgz\n")
    _w(root, "config/projects/scenario_config_x.csv",
       "f;X;Y\n"
       "gms$s14_grouped_b;9;\n"
       "gms$yields;real_b;ghost_dir\n"                                    # A11: near miss X, positive Y
       "input['cellular'];rev1.2_other_cell.tgz;rev1.1_cell.tgz\n")      # A13: near miss X, positive Y
    # A13 key forms besides input['x']: input$x, input[["x"]], cfg$input['x'] (each a positive), and
    # an input$x slot at the default's revision in the same column (near miss)
    _w(root, "config/projects/scenario_config_forms.csv",
       "f;F1;F2;F3\n"
       "input$cellular;rev1.0_cell.tgz;;\n"
       'input[["regional"]];;rev0.9_reg.tgz;\n'
       "cfg$input['cellular'];;;rev1.3_cell.tgz\n"
       "input$regional;rev1.2_reg2.tgz;;\n")
    # --- start layer regeneration targets ---
    _w(root, "scripts/start_functions.R",
       '  gms::writeSets(sets, "core/sets.gms")\n'
       '    f <- "./modules/14_yields/input/f14_demand.csv"\n'
       '    write.magpie(out[notGLO,,],f)\n'
       '  if(cfg$recalc_npi_ndc=="ifneeded") {\n'                                                    # line 4
       '    aff_pol        <- magclass::read.magpie("modules/14_yields/input/npi_ndc_aff_pol.cs3")\n'
       '    ad_aolc_pol    <- magclass::read.magpie("modules/35_natveg/input/npi_ndc_ad_aolc_pol.cs3")\n'
       '    ad_pol         <- ad_aolc_pol[,,"forest"]\n'
       '    aolc_pol       <- ad_aolc_pol[,,"other"]\n'
       '    affexp_missing <- (cfg$gms$c32_aff_policy == "affexp") &&\n'                          # line 9
       '                        !("affexp" %in% magclass::getNames(aff_pol))\n'
       '    if((all(aff_pol == 0)  && (cfg$gms$c32_aff_policy != "none"))  ||\n'                  # line 11
       '       (all(ad_pol == 0)   && (cfg$gms$c35_ad_policy != "none"))   ||\n'
       '       affexp_missing)\n'
       '    {\n'
       '      cfg$recalc_npi_ndc <- TRUE\n'
       '    } else cfg$recalc_npi_ndc <- FALSE\n'                                                   # line 16
       '  }\n'
       '  if(cfg$recalc_npi_ndc){\n'                                                             # line 18
       '    calc_NPI_NDC(policyregions=cfg$policyregions)\n'
       '  }\n'
       '  getReportData(cfg$path_to_report_bioenergy, cfg$path_to_report_ghgprices)\n'              # line 21
       'getReportData <- function(path_to_report_bioenergy, path_to_report_ghgprices = NA) {\n'
       '  .bioenergyDemand <- function(mag) {\n'
       '    f <- "./modules/60_bioenergy/input/reg.2ndgen_bioenergy_demand.csv"\n'
       '    write.magpie(out[notGLO,,],f)\n'                                                      # line 25
       '  }\n'
       '  .emissionPrices <- function(mag) {\n'
       '    f <- "./modules/56_ghg_policy/input/f56_pollutant_prices_coupling.cs3"\n'
       '    write.magpie(out[notGLO,,],f)\n'                                                      # line 29
       '  }\n'
       '  if (!is.na(path_to_report_bioenergy)) {  # a { in a comment\n'                           # line 31
       '    .bioenergyDemand(mag)\n'
       '    if (path_to_report_ghgprices %in% path_to_report_bioenergy) {\n'                     # line 33
       '      .emissionPrices(mag)\n'
       '    }\n'
       '  }\n'
       '  if (!is.na(path_to_report_ghgprices) && ! path_to_report_ghgprices %in% path_to_report_bioenergy) {\n'  # 37
       '    .emissionPrices(ghgmag)\n'
       '  }\n'
       '}\n')
    _w(root, "scripts/npi_ndc/start_npi_ndc.R",
       '                         outfolder_ad_aolc   = c("policies/","../../modules/35_natveg/input/"),\n'
       '                         outfolder_aff   = c("policies/","../../modules/14_yields/input/"),\n'
       '                         out_ad_file     = "npi_ndc_ad_aolc_pol.cs3",\n'
       '                         out_aff_file    = "npi_ndc_aff_pol.cs3") {\n'
       '  adfiles <- paste0(outfolder_ad_aolc, out_ad_file)\n'
       '  write.magpie(round(ad_aolc_pol, 6), adfiles[1])\n'                                     # line 6
       '  if (length(adfiles) > 1) {\n'
       '    for (i in 2:length(adfiles)) file.copy(adfiles[1],adfiles[i], overwrite=TRUE)\n'      # line 8
       '  }\n'
       '  afffiles <- paste0(outfolder_aff, out_aff_file)\n'
       '  write.magpie(round(aff_pol, 6), afffiles[1])\n'                                       # line 11
       '  if(length(afffiles) > 1) for (i in 2:length(afffiles)) file.copy(afffiles[1],afffiles[i], overwrite=TRUE)\n')
    # --- inputs: listed files, one present with a header, one absent ---
    _w(root, "modules/14_yields/input/f14_yields.cs3",
       "* description: Yields\n* unit: t per ha\n* origin: calcOutput(type = \"Yields\")\n* creation date: x\n")
    _w(root, "modules/14_yields/input/files", "* list of files\nf14_yields.cs3\nf14_missing.cs3\n")


def _tree_hash(d: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(d.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(d).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def _load(out: Path, name: str) -> dict:
    return json.loads((out / f"{name}.json").read_text(encoding="utf-8"))


def fixture_checks(checks: list) -> None:
    with tempfile.TemporaryDirectory() as td:
        root, out1, out2 = Path(td) / "tree", Path(td) / "o1", Path(td) / "o2"
        write_fixture(root)
        _, ctx, active, _ = builder.build_ctx(root, out1, sha="fixture")
        builder.build(root, out2, sha="fixture")
        checks.append(("fixture: two builds byte-identical", _tree_hash(out1) == _tree_hash(out2)))
        # --- input_columns (on-demand; written to its own dir so the byte-identity check above is untouched) ---
        out3 = Path(td) / "o3"
        out3.mkdir()
        builder.build_ondemand(root, out3, ctx, active, "fixture", input_columns=True)
        ic = _load(out3, "input_columns")
        byfile = {r["file"].rsplit("/", 1)[-1]: r for r in ic["rows"]}
        x = byfile.get("f14_x.cs3", {})
        checks.append(("input_columns: member with no column + column with no member -> defect",
                       x.get("status") == "defect" and x.get("missing_members") == ["opt_b"] and x.get("extra_columns") == ["extra_col"]))
        checks.append(("input_columns: `$if \"%key%\" == other` include skipped at the cfg value (wrong header NOT reported)",
                       byfile.get("f14_x_optb.cs3", {}).get("status") == "skipped"
                       and byfile["f14_x_optb.cs3"]["guard_value"] == "opt_a" and byfile["f14_x_optb.cs3"]["guard_source"] == "config/default.cfg"))
        pr = byfile.get("f14_prec.cs3", {})
        checks.append(("input_columns: default.cfg value wins over the file's own $setglobal ($Ifi, case-insensitive) and the disagreement is noted",
                       pr.get("status") == "skipped" and pr.get("guard_value") == "cfgval" and "cfg wins" in pr.get("note", "")))
        checks.append(("input_columns: hard include of a missing file -> missing", byfile.get("f14_gone.cs3", {}).get("status") == "missing"))
        checks.append(("input_columns: `$if exist` include of a missing file -> missing_exist_guarded",
                       byfile.get("f14_maybe.cs3", {}).get("status") == "missing_exist_guarded"))
        pol = byfile.get("npi_ndc_aff_pol.cs3", {})
        checks.append(("input_columns: regen-listed file lands under `regenerated` with its finding, never under defects (L3-1)",
                       pol.get("status") == "regenerated" and pol.get("missing_members") == ["opt_b"]
                       and not any(r["status"] == "defect" and r["regenerated"] for r in ic["rows"])))
        ok = byfile.get("f14_ok.cs3", {})
        checks.append(("input_columns NEGATIVE CONTROL: non-`dummy` row-key placeholder + case-different label -> clean",
                       ok.get("status") == "clean" and ok.get("placeholders") == ["t_all"] and ok.get("n_columns") == 2))
        checks.append(("input_columns: `parameter` list-form file -> existence only", byfile.get("f14_list.cs4", {}).get("status") == "list_form"))
        checks.append(("input_columns: stats add up", ic["stats"]["includes"] == 8 and ic["stats"]["defect"] == 1 and ic["stats"]["clean"] == 1))
        checks.append(("input_columns: rendered headings present",
                       "NOT a defect" in (out3 / "input_columns.md").read_text(encoding="utf-8")))
        sw = _load(out1, "switch_index")
        by = {e["key"]: e for e in sw["entries"]}
        e = by["s14_yld_past_switch"]
        sites = {s["where"]: s for s in e["sites"]}
        checks.append(("whitespace-* continuation line IS a read (L3-2)",
                       "modules/14_yields/real_a/equations.gms:6" in sites
                       and sites["modules/14_yields/real_a/equations.gms:6"]["role"] == "read"))
        checks.append(("column-0 comment is NOT a read", "modules/14_yields/real_a/equations.gms:1" not in sites))
        checks.append(("$ontext block is NOT a read", "modules/14_yields/real_a/equations.gms:3" not in sites))
        checks.append(("read in a dead phase file is tagged active-dead-phase",
                       sites.get("modules/14_yields/real_a/nl_fix.gms:1", {}).get("tag") == "active-dead-phase"))
        checks.append(("declaration line tagged as declaration, not read",
                       sites.get("modules/14_yields/real_a/input.gms:7", {}).get("role") == "declaration"))
        checks.append(("scalar form + code default parsed", e["declaration"]["form"] == "scalar"
                       and e["declaration"]["value"] == "0"))
        checks.append(("grouped key inherits the group comment (L1-5)",
                       "both keys in this group" in " ".join(by["s14_grouped_b"]["comment_before"])))
        checks.append(("key-then-options comment kept as comment_after (L5-5)",
                       "options: SSP1" in " ".join(by["c14_after"]["comment_after"])))
        checks.append(("a comment block right above the next key is that key's heading, not the text of the key before it (C02)",
                       by["c_timesteps"]["comment_after"] == [] and "opt_a" in " ".join(by["c14_scen"]["comment_before"])))
        checks.append(("a place that only names a switch in a text, and one that assigns it, are no reads; the other settings of "
                       "default.cfg are listed",
                       {s["role"] for e2 in sw["entries"] for s in e2["sites"]} <= {"declaration", "read", "assignment", "text"}
                       and {"title", "input"} <= {x["name"] for x in sw["settings"]}))
        checks.append(("`=` assignment parsed as a key (L5-7)",
                       by.get("c14_eq_key", {}).get("op") == "=" and by["c14_eq_key"]["declaration"]["form"] == "setglobal"))
        checks.append(("$setglobal key read only as %key%",
                       [s["where"] for s in by["c14_after"]["sites"] if s["role"] == "read"]
                       == ["modules/14_yields/real_a/equations.gms:7"]))
        checks.append(("dead key flagged", sw["dead_keys"] == ["s14_dead_key"]))
        checks.append(("commented-out key ignored", "s14_commented" not in by))
        checks.append(("prefix-less assignment flagged (finding-4 class)",
                       [b["name"] for b in sw["bare_assignments"]] == ["c14_bare_line"]))
        checks.append(("switch with no cfg key listed (L2-4)",
                       any(x["name"] == "s14_nokey" and x["value"] == "3" for x in sw["no_cfg_key_switches"])))
        checks.append(("module selector form", by["yields"]["declaration"]["form"] == "module"
                       and by["yields"]["declaration"]["value"] == "real_a"))
        checks.append(("trailing def note kept", by["s14_yld_past_switch"]["note"] == "def = 0"))
        ri = _load(out1, "realization_index")
        rows = {r["module"]: r for r in ri["rows"]}
        checks.append(("alternatives = wired + present only", rows["14_yields"]["alternatives"] == ["real_b"]))
        checks.append(("ghost dir excluded from alternatives (L5-3)", rows["14_yields"]["ghost_dirs"] == ["ghost_dir"]))
        checks.append(("active optimization detected", ri["active_optimization"] == "80_optimization/nlp_x"))
        checks.append(("phase-inclusion matrix (L1-2)",
                       [h["phase"] for h in ri["optimization_phases"]["80_optimization/lp_y"]] == ["nl_fix", "nl_release"]))
        checks.append(("dead phase file at default (a file $include'd by another phase file is live)",
                       [d["file"] for d in ri["dead_phase_files"]] == ["modules/14_yields/real_a/nl_fix.gms"]))
        checks.append(("phase sequence from main.gms + calculations.gms",
                       [p["phase"] for p in ri["phase_sequence"]]
                       == ["sets", "declarations", "input", "equations", "start", "preloop", "scaling", "presolve", "solve",
                           "postsolve"]))
        stages = {p["phase"]: p["stage"] for p in ri["phase_sequence"]}
        checks.append(("phase stages read from the loops around each $batinclude: before the time loop, in it, "
                       "inside a while in it (a `loop (` in a string, a comment or a $ line opens no block)",
                       [stages[k] for k in ("input", "start", "preloop")] == ["before the time loop (once)"] * 3
                       and stages["presolve"] == stages["postsolve"] == "in the time loop (each time step)"
                       and stages["solve"] == "in the time loop, inside `while (sx = 0, ...)` (each pass of it)"))
        pblocks = {p["phase"]: p["blocks"] for p in ri["phase_sequence"]}
        checks.append(("a loop over a set is not the time loop; its label is balanced",
                       stages["scaling"] == "outside the time loop, inside `loop (i$(ord(i) = 1), ...)` (each pass of it)"))
        checks.append(("a comma inside nested parentheses neither ends the header nor is lost from it",
                       pblocks["presolve"] == ["loop (t$(ord(t) > min(0, 1))"]
                       and pblocks["solve"] == ["loop (t$(ord(t) > min(0, 1))", "while (sx = 0"]))
        checks.append(("a phase whose active files hold declarations only is labelled compiled, not executed; "
                       "one with an assignment or a $ line that includes or guards a statement is not",
                       stages["sets"] == stages["declarations"] == "before the time loop (compiled, not executed)"
                       and stages["input"] == "before the time loop (once)"))
        checks.append(("the equations phase (definitions and declarations only) is labelled compiled; generated at "
                       "each solve, not before the time loop (once)",
                       stages["equations"] == "compiled; generated at each solve"))
        from gams_index.realizations import declarations_only, phase_kind
        dd = out1.parent / "decl_only_cases"
        dd.mkdir(exist_ok=True)
        decl_cases = {"plain.gms": ("sets\n a / a1 /\n;\nalias(a, b);\n$setglobal x y\nparameters\n p(a) x\n;\n;\n", True),
                      "incl.gms": ('sets\n a / a1 /\n;\n$include "./other.gms"\n', False),
                      "guard.gms": ("scalars s / 1 /;\n$if set x s = 2;\n", False),
                      "attr.gms": ("model m / all /;\nm.solprint = 0;\n", False),
                      "model.gms": ("model m / q1, q2 /;\nmodels m2 / all /;\n", True),
                      "display.gms": ("parameters p / 1 /;\ndisplay p;\n", False),
                      "option.gms": ("scalars s / 1 /;\noption limrow = 0;\n", False),
                      "eqdef.gms": ("equations q(j) x;\nq(j)$(pm_x(j) >= 1) .. vm_yld(j) =g= 0;\n", False),
                      "eqstring.gms": ('display "a .. b =e= c";\n', False),
                      "norel.gms": ("x(i) .. y;\n", False)}
        for name, (text, _) in decl_cases.items():
            (dd / name).write_text(text, encoding="utf-8")
        checks.append(("declarations_only: declarations, alias, an empty `;`, a $setglobal and model statements are "
                       "declarations; an $include, a $ line guarding a statement, a model attribute, display, option "
                       "and an equation definition are not",
                       all(declarations_only([dd / n]) == want for n, (_, want) in decl_cases.items())))
        # the exact kind, so that a mutant of the equation-definition recogniser cannot hide behind
        # declarations_only == False: a `..` inside a string has no equation head (EQ_HEAD_RE), and a
        # `..` with no relation after it (EQ_REL_RE) is no definition
        kinds = {n: phase_kind([dd / n]) for n in ("eqdef.gms", "eqstring.gms", "norel.gms", "plain.gms")}
        checks.append(("phase_kind: an equation definition with declarations -> definitions; a `..` in a displayed "
                       "string and a `..` without a relation -> executable; declarations -> declarations",
                       kinds == {"eqdef.gms": "definitions", "eqstring.gms": "executable",
                                 "norel.gms": "executable", "plain.gms": "declarations"}))
        ritext = (out1 / "realization_index.md").read_text(encoding="utf-8")
        head = ritext.split("## Phase sequence", 1)[-1].split("\n- ", 1)[0]
        checks.append(("the phase sequence header names both labels read from file contents, not from the loops",
                       "read from the contents of the phase's files" in head
                       and '"before the time loop (compiled, not executed)"' in head
                       and '"compiled; generated at each solve"' in head))
        checks.append(("the realization index labels no phase compile-time or run-time (every phase is compiled)",
                       "compile-time" not in ritext and "run-time:" not in ritext
                       and "- in the time loop (each time step): `presolve`" in ritext))
        checks.append(("phase files in realization.gms order",
                       rows["14_yields"]["phase_files"][:3] == ["sets", "declarations", "input"]))
        # --- equations ---
        eq = _load(out1, "equation_index")
        f14 = [f for f in eq["files"] if f["file"] == "modules/14_yields/real_a/equations.gms"][0]
        names = {e["name"]: e for e in f14["equations"]}
        checks.append(("equations: both parsed; body verbatim keeps the %setglobal% slice (L2-3)",
                       set(names) == {"q14_yield", "q14_cap"} and '"%c14_after%"' in names["q14_yield"]["body"]))
        checks.append(("equations: line/end point at the head and the `;` line",
                       (names["q14_yield"]["line"], names["q14_yield"]["end"]) == (5, 7)))
        checks.append(("equations: $-conditioned head and macro symbol captured",
                       names["q14_cap"]["condition"].startswith("$(") and "m_cap" in names["q14_cap"]["rhs"]
                       and names["q14_cap"]["rel"] == "=l="))
        # --- goxygen ---
        gx = _load(out1, "goxygen_extract")
        m14 = [m for m in gx["modules"] if m["module"] == "14_yields"][0]
        files14 = {f["file"]: f for r in m14["realizations"] for f in r["files"]}
        checks.append(("goxygen: module.gms @title/@description extracted",
                       any("@title" in x["text"] for x in m14["module_gms"] if x["kind"] == "doc")))
        checks.append(("goxygen: file NOT listed in realization.gms is still walked (L2-7)",
                       "modules/14_yields/real_a/exomacro.gms" in files14))
        items_eq = files14["modules/14_yields/real_a/equations.gms"]["items"]
        checks.append(("goxygen: doc run names the equation it precedes",
                       any(x["kind"] == "next_equation" and x["text"] == "q14_cap" for x in items_eq)))
        items_pre = files14["modules/14_yields/real_a/presolve.gms"]["items"]
        checks.append(("goxygen: @code block keeps its code",
                       any(x["kind"] == "code" and "pm_x(j) = pm_x(j);" in x["text"] for x in items_pre)))
        checks.append(("goxygen: alternative realization flagged",
                       [r["status"] for r in m14["realizations"]] == ["active", "alternative"]))
        # A bare `@stop` (closing a @description, not a @code block) must not emit a closing fence:
        # the 2026-08-28 real-tree product had 46 openers and 55 closers and failed the repo gate's
        # unclosed-code-block check (validate_consistency.sh Check 13).
        gx_md = (out1 / "goxygen_extract.md").read_text(encoding="utf-8").splitlines()
        n_open = sum(1 for l in gx_md if l.startswith("```gams"))
        n_close = sum(1 for l in gx_md if l.strip() == "```")
        checks.append((f"goxygen: rendered fences balanced ({n_open} openers, {n_close} closers; bare @stop emits none; a second @code inside a block opens none)",
                       n_open == n_close))
        # --- declarations ---
        sy = _load(out1, "declarations_index")
        allsy = {(g["scope"], s["name"]): s for g in sy["groups"] for s in g["symbols"]}
        va = allsy.get(("modules/14_yields/real_a", "vm_yld"), {})
        checks.append(("declarations: variable with domain + unit", va.get("kind") == "variable"
                       and va.get("domain") == "j" and va.get("unit") == "t per ha"))
        pa = allsy.get(("modules/14_yields/real_a", "p14_area"), {})
        checks.append(("declarations: parameter unit (mio. ha)", pa.get("unit") == "mio. ha" and pa.get("domain") == "j,kcr"))
        sc = allsy.get(("modules/14_yields/real_a", "s14_yld_past_switch"), {})
        checks.append(("declarations: scalar default from input.gms", sc.get("kind") == "scalar" and sc.get("default") == "0"))
        fy = allsy.get(("modules/14_yields/real_a", "f14_yields"), {})
        checks.append(("declarations: keyword-on-line one-liner parsed", fy.get("kind") == "parameter" and fy.get("unit") == "t per ha"))
        checks.append(("declarations: equation kind", allsy.get(("modules/14_yields/real_a", "q14_cap"), {}).get("kind") == "equation"))
        # --- bounds ---
        bd = _load(out1, "bounds_index")
        b14 = [b for g in bd["groups"] if g["scope"] == "modules/14_yields/real_a" for b in g["bounds"]]
        bykey = {(b["attr"], b["phase"]): b for b in b14}
        checks.append(("bounds: .fx in nl_fix captured with phase",
                       bykey.get(("fx", "nl_fix"), {}).get("variable") == "vm_yld"))
        from gams_index import bounds as bounds_mod
        bd_md = bounds_mod.render(bd)
        nl_row = [l for l in bd_md.splitlines() if "modules/14_yields/real_a/nl_fix.gms:1" in l]
        other_rows = [l for l in bd_md.splitlines() if l.startswith("| `") and "real_a/" in l and "nl_fix.gms" not in l]
        checks.append(("bounds: a row in a phase file the active optimization realization does not batinclude (nl_fix "
                       "in the fixture) is marked per row 'not compiled in default'; rows of compiled phases are not",
                       bykey.get(("fx", "nl_fix"), {}).get("compiled") is False and len(nl_row) == 1
                       and "nl_fix (not compiled in default)" in nl_row[0] and other_rows
                       and not any("not compiled in default" in l for l in other_rows)
                       and bd["stats"]["active_not_compiled_at_default"] >= 1))
        up = bykey.get(("up", "presolve"), {})
        checks.append(("bounds: $-conditioned LHS with `=` inside the condition",
                       up.get("slice") == 'j,"tece"' and up.get("condition") == "$(ord(j) = 1)" and up.get("rhs") == "10"))
        checks.append(("bounds: a level READ on the right-hand side is NOT a bound",
                       not any(b["attr"] == "l" for b in b14)))
        # --- sets ---
        st = _load(out1, "sets_index")
        byname = {x["name"]: x for x in st["static"]}
        checks.append(("sets: range c1*c3 expanded", byname["j"]["members"] == ["c1", "c2", "c3"]))
        checks.append(("sets: quoted description containing a comma is NOT split into members (builder finding)",
                       byname.get("clim14", {}).get("members") == ["Aw", "Bs"]))
        checks.append(("sets: mapping rendered as pairs with a range inside",
                       byname["cell"]["pairs"] == [("A", ["c1", "c2"]), ("B", ["c3"])]
                       or byname["cell"]["pairs"] == [["A", ["c1", "c2"]], ["B", ["c3"]]]))
        checks.append(("sets: full tuples in every dimension, blanks round the dot or not, groups, ranges, texts and a line that "
                       "ends in a dot",
                       sets.tuples('a . (b1*b2, c) .d "text, with a comma"\n e.f.\n  (g,h), "x y" .z') ==
                       [("a", "b1", "d"), ("a", "b2", "d"), ("a", "c", "d"), ("e", "f", "g"), ("e", "f", "h"), ("x y", "z")]
                       and sets.tuples("0--4, 100+, 2100kcal, a01*a03") ==
                       [("0--4",), ("100+",), ("2100kcal",), ("a01",), ("a02",), ("a03",)]
                       and sets.spelled(sets.tuples("1*2200")) == ["1*2200"] and len(sets.tuples("1*2200")) == 2200))
        checks.append(("sets: a declaration without a list is kept, apart from the static sets",
                       any(x["name"] == "dyn2" and not x["lists"] for x in st["other"])))
        checks.append(("sets: alias captured", any(a["alias"] == ["j", "j2"] for a in st["aliases"])))
        dyn = {(d["name"], d["where"].split(":")[0]) for d in st["dynamic"]}
        checks.append(("sets: dynamic set in core/sets.gms and in a presolve file",
                       ("dyn2", "core/sets.gms") in dyn and ("ac_est2", "modules/14_yields/real_a/presolve.gms") in dyn))
        # --- runscripts ---
        rs = _load(out1, "runscript_layer")
        sc = {x["script"]: x for x in rs["scripts"]}
        pa = sc.get("scripts/start/projects/proj_a.R", {})
        checks.append(("runscripts: top-level script included", "scripts/start/default.R" in sc))
        checks.append(("runscripts: setScenario columns + loop variable captured (L2-5/L5-6)",
                       pa.get("setScenario", [{}])[0].get("columns") == ["NDC"]
                       and pa["setScenario"][0]["variables"][0]["name"] == "ssp"
                       and '"SSP1"' in (pa["setScenario"][0]["variables"][0]["loop_values"] or "")))
        ga = {a["key"]: a for a in pa.get("gms_assignments", [])}
        checks.append(("runscripts: loop-variable value tagged unresolved with its vector",
                       ga.get("c14_after", {}).get("value") == "unresolved:ssp" and '"SSP2"' in ga["c14_after"].get("varies_over", "")))
        checks.append(("runscripts: conditional literal resolves to a candidate set",
                       ga.get("c14_eq_key", {}).get("value", "").startswith("one of {") and "ann_bph" in ga["c14_eq_key"]["value"]))
        checks.append(("runscripts: multi-line cfg$input block joined",
                       any("rev1_cell.tgz" in a["value"] for a in pa.get("input_assignments", []))))
        checks.append(("runscripts: source()d helper recorded", "scripts/start_functions.R" in pa.get("sources", [])))
        ex = {(a["key"], a["value"]) for a in sc.get("scripts/start/extra/test_x.R", {}).get("gms_assignments", [])}
        checks.append(("runscripts: a script under scripts/start/extra/ is read, `=` assignments included",
                       ("yields", '"real_gone_jan20"') in ex and ("optimization", '"lp_y"') in ex))
        checks.append(("runscripts: an assignment after `;` is read; a value after `{` ends at `}`",
                       {"key": "optimization", "line": 14, "value": '"lp_y"'} in sc["scripts/start/extra/test_x.R"]["gms_assignments"]
                       and {"key": "yields", "line": 15, "value": '"real_brace_gone_jul19"'} in sc["scripts/start/extra/test_x.R"]["gms_assignments"]))
        sf = {x["line"]: x for x in sc.get("scripts/start/extra/scen_forms.R", {}).get("setScenario", [])}
        checks.append(("runscripts: setScenario `scenario_config =` is recorded as such, never as a column (named or third positional)",
                       sf.get(1, {}).get("columns") == ["SSP2", "NDC"] and sf[1].get("scenario_config") == '"config/projects/scenario_config_x.csv"'
                       and sf.get(8, {}).get("columns") == ["Y"] and sf[8].get("scenario_config") == '"config/projects/scenario_config_x.csv"'
                       and not any("/" in c or c.endswith(".csv") for x in sf.values() for c in x["columns"])))
        checks.append(("runscripts: setScenario arguments matched by name (`cfg=cfg,scenario=s`; reordered `scenario_config=, scenario=, cfg=`)",
                       sf.get(3, {}).get("columns") == [] and [v["name"] for v in sf[3]["variables"]] == ["s"]
                       and '"SSP1"' in (sf[3]["variables"][0]["loop_values"] or "")
                       and sf.get(6, {}).get("columns") == ["X"] and sf[6]["variables"] == [] and sf[6]["unresolved"] == []))
        checks.append(("runscripts NEAR MISS (fix-audit MEDIUM-1): a setScenario variable used after its loop's body carries no loop vector",
                       sf.get(10, {}).get("columns") == ["NDC"] and sf[10]["variables"] == [{"name": "s", "loop_values": None}]))
        checks.append(("runscripts NEGATIVE CONTROL: a non-literal scenario argument is unresolved, never mined for quoted columns",
                       sf.get(5, {}).get("columns") == [] and len(sf[5]["unresolved"]) == 1 and sf[5]["unresolved"][0].startswith("trimws(")
                       and sf.get(7, {}).get("columns") == [] and sf[7]["unresolved"] == ["x[[k]]$fsec"]
                       and sf.get(9, {}).get("columns") == ["NDC"] and [v["name"] for v in sf[9]["variables"]] == ["ssp2"]
                       and sf[9]["unresolved"] == ['paste0("a", "b")']))
        tx5 = {(a["line"], a["key"]): a["value"] for a in sc["scripts/start/extra/test_x.R"]["gms_assignments"]}
        checks.append(("runscripts: a value is cut at the `;` that follows it, and the assignment after the `;` is its own entry",
                       tx5.get((36, "yields")) == '"real_semi_cut_gone_jan01"' and tx5.get((36, "optimization")) == '"lp_y"'))
        checks.append(("runscripts: an escaped quote inside a string does not end it (the assignment after `cat(\"a\\\"b\");` is read); "
                       "an apostrophe in a comment opens no string (the next line's line-start assignment is read)",
                       tx5.get((37, "yields")) == '"real_after_escape_gone_jan01"'
                       and tx5.get((39, "yields")) == '"real_after_apostrophe_gone_jan01"'))
        checks.append(("runscripts: a single-quoted setScenario column is a column",
                       sf.get(11, {}).get("columns") == ["SSP2", "NDC"] and sf[11]["variables"] == [] and sf[11]["unresolved"] == []))
        csv = {c["file"]: c for c in rs["scenario_csvs"]}
        checks.append(("runscripts: scenario CSV column -> keys (incl. input swap)",
                       [x["key"] for x in csv["config/scenario_config.csv"]["columns"]["NDC"]] == ["gms$s14_grouped_b", "input['regional']"]))
        checks.append(("runscripts: config/projects/*.csv included", "config/projects/scenario_config_x.csv" in csv))
        # --- inputs ---
        inp = _load(out1, "input_inventory")
        lst = [l for m in inp["modules"] for l in m["lists"]]
        files = {f["file"]: f for l in lst for f in l["files"]}
        checks.append(("inputs: header fields read; absent file reported",
                       files.get("f14_yields.cs3", {}).get("unit") == "t per ha" and files["f14_yields.cs3"]["origin"].startswith("calcOutput")
                       and files.get("f14_missing.cs3", {}).get("present") is False))
        checks.append(("inputs: revision parsed from cfg$input", inp["input_revision"] == {}
                       or "regional" in inp["input_revision"]))
        # --- regen ---
        rg = _load(out1, "regenerated_at_run_start")
        paths = {x["path"] for x in rg["items"]}
        checks.append(("regen: writeSets, write.magpie (comma-laden first arg) and npi_ndc targets found",
                       {"core/sets.gms", "modules/14_yields/input/f14_demand.csv", "modules/14_yields/input/npi_ndc_aff_pol.cs3",
                        "modules/35_natveg/input/npi_ndc_ad_aolc_pol.cs3"} <= paths))
        npi_items = [x for x in rg["items"] if "npi_ndc" in x["path"]]
        checks.append(("regen: an NPI/NDC file's statement is conditional and says the product reads no values; no bare "
                       "'is a placeholder' claim",
                       bool(npi_items) and all("does not read the values" in x["mechanism"]
                                               and "is a placeholder" not in x["mechanism"] for x in npi_items)
                       and "is a placeholder" not in regen.render(rg)))
        npi = {x["path"].rsplit("/", 1)[-1]: x for x in npi_items}
        aff, ad = npi.get("npi_ndc_aff_pol.cs3", {}), npi.get("npi_ndc_ad_aolc_pol.cs3", {})
        joint = ('any one test of scripts/start_functions.R:4-16 holds: npi_ndc_aff_pol.cs3 lacking the column "affexp" '
                 'while c32_aff_policy is "affexp" (:9); npi_ndc_aff_pol.cs3 all zeros while c32_aff_policy is not "none" '
                 '(:11); the "forest" slice of npi_ndc_ad_aolc_pol.cs3 all zeros while c35_ad_policy is not "none" (:12). '
                 'That one flag rewrites all NPI/NDC files together')
        checks.append(("regen: each NPI/NDC file states the ONE flag's joint condition, every test with its file (and "
                       "slice) and line, the line that runs the recalculation, and the default in config/default.cfg",
                       all(joint in x.get("mechanism", "") and "cfg$recalc_npi_ndc is TRUE at scripts/start_functions.R:18 "
                           '(default "ifneeded", config/default.cfg:29)' in x.get("mechanism", "") for x in (aff, ad))
                       and aff.get("trigger") == ["scripts/start_functions.R:4-16", "scripts/start_functions.R:18"]))
        checks.append(("regen: the missing-column test reads the afforestation file only",
                       [x["kind"] for x in aff.get("condition", []) if x["file"].endswith("aff_pol.cs3")]
                           == ["missing", "zeros"]))
        checks.append(("regen: the write and copy lines of start_npi_ndc.R are cited per file",
                       "writes it at :11 and copies it into this folder at :12" in aff.get("mechanism", "")
                       and "writes it at :6 and copies it into this folder at :8" in ad.get("mechanism", "")
                       and aff.get("where") == "scripts/npi_ndc/start_npi_ndc.R:11"))
        cpl = {x["path"].rsplit("/", 1)[-1]: x for x in rg["items"]}
        bio = cpl.get("reg.2ndgen_bioenergy_demand.csv", {})
        ghg = cpl.get("f56_pollutant_prices_coupling.cs3", {})
        checks.append(("regen: a coupling file's line states the `if` tests around its write (through the helper's "
                       "calls), the configuration keys and their NA defaults, and that a default run does not rewrite it",
                       bio.get("where") == "scripts/start_functions.R:25"
                       and "only when all of these hold at scripts/start_functions.R: `!is.na(path_to_report_bioenergy)` "
                           "(:31). path_to_report_bioenergy is cfg$path_to_report_bioenergy (passed at :21; default NA, "
                           "config/default.cfg:30)" in bio.get("mechanism", "")
                       and bio.get("trigger") == ["scripts/start_functions.R:31"] and bio.get("default_run") is False
                       and "so a default run does not rewrite this file" in bio.get("mechanism", "")
                       and ghg.get("condition") == [
                           [{"line": 31, "test": "!is.na(path_to_report_bioenergy)"},
                            {"line": 33, "test": "path_to_report_ghgprices %in% path_to_report_bioenergy"}],
                           [{"line": 37, "test": "!is.na(path_to_report_ghgprices) && ! path_to_report_ghgprices %in% "
                                                 "path_to_report_bioenergy"}]]
                       and "default NA, config/default.cfg:31)" in ghg.get("mechanism", "")
                       and ghg.get("default_run") is False
                       and "each only under the condition named on its line" in regen.render(rg)))
        with tempfile.TemporaryDirectory() as td2:
            _w(Path(td2), "scripts/start_functions.R",
               'load <- function(cfg) {\n  gms::writeSets(sets, "core/sets.gms")\n}\n'
               '  if(new_data | cfg$force_download) {\n    download_and_update(cfg)\n  }\n'
               '  if(cfg$recalc_npi_ndc=="ifneeded") {\n    lock_missing <- !file.exists("modules/32_f/input/lock.cs3")\n'
               '      cfg$recalc_npi_ndc <- FALSE\n  }\n  calib_file <- "modules/14_y/input/calib.csv"\n'
               '  if(cfg$recalibrate_y=="ifneeded") {\n  }\n')
            _w(Path(td2), "config/default.cfg", 'cfg$recalibrate <- TRUE\ncfg$recalibrate_y <- FALSE   # def = FALSE\n')
            _w(Path(td2), "scripts/npi_ndc/start_npi_ndc.R",
               '  outfolder_aff = c("policies/","../../modules/32_f/input/"),\n  out_lock_file = "lock.cs3") {\n'
               '  lockfiles <- paste0(outfolder_aff, out_lock_file)\n  write.magpie(x, lockfiles[1])\n')
            got = {x["path"]: x["mechanism"] for x in regen.build(Path(td2), {})["items"]}
        checks.append(("regen: a third NPI/NDC file and its file.exists test, a calibration file, and the condition of the sets",
                       "lock.cs3 not there (:8)" in got.get("modules/32_f/input/lock.cs3", "") 
                       and "`cfg$recalibrate_y`, FALSE in config/default.cfg:2;" in got.get("modules/14_y/input/calib.csv", "")
                       and "only when `new_data | cfg$force_download` at scripts/start_functions.R:5" in got["core/sets.gms"]))
        top = cpl.get("f14_demand.csv", {})
        on = regen.coupling_condition(
            ['g <- function(p) {', '  h <- function() {', '    f <- "./modules/x/input/a.cs3"', '    write.magpie(o,f)',
             '  }', '  if (!is.na(p)) {', '    h()', '  }', '}', 'g(cfg$rep)'], 4, ['cfg$rep <- "x.mif"'])
        bare_call = regen.coupling_condition(
            ['g <- function(p) {', '  h <- function() {', '    write.magpie(o,f)', '  }', '  if (!is.na(p)) {',
             '    h()', '  }', '  h()', '}', 'g(cfg$rep)'], 3, ['cfg$rep <- NA'])
        checks.append(("regen: a write with no `if` around it says the product found none; a test on a key whose default "
                       "is set, or one call outside any `if`, is not called off in a default run",
                       "found no `if` around the write" in top.get("mechanism", "") and top.get("default_run") is None
                       and on["default_run"] is True and "does not rewrite" not in regen.coupling_words(on)
                       and bare_call["default_run"] is True
                       and "no test (a call outside any `if`)" in regen.coupling_words(bare_call)))
        bare = regen.npi_condition(['  if(cfg$recalc_npi_ndc=="ifneeded") {'], [])
        checks.append(("regen: a block it cannot parse gives no tests, and the line says to read the block",
                       bare["tests"] == [] and "could not parse the tests" in regen.npi_mechanism("x", bare, "w")))
        # --- anomalies ---
        an = _load(out1, "anomaly_report")
        A = {c["id"]: c["items"] for c in an["checks"]}
        checks.append(("anomalies A1: dead key with no near-miss noise", [x["key"] for x in A["A1"]] == ["s14_dead_key"]))
        checks.append(("anomalies A3: prefix-less assignment", [x["name"] for x in A["A3"]] == ["c14_bare_line"]))
        checks.append(("anomalies A4: $setglobal never expanded (c14_eq_key) but not the used ones",
                       [x["name"] for x in A["A4"]] == ["c14_eq_key"]))
        from gams_index import anomalies as anomalies_mod
        sw = [{"name": "c35_ad_policy", "uses": ["m/p.gms:70", "m/p.gms:71"]}, {"name": "c35_aolc_policy", "uses": []},
              {"name": "c35_ad_scen", "uses": ["m/p.gms:9"]}, {"name": "c36_ad_policy", "uses": ["m/q.gms:1"]},
              {"name": "c35_other_policy", "uses": []}]
        sib = anomalies_mod.siblings_read("c35_aolc_policy", sw)
        checks.append(("anomalies A4: a never-expanded switch names the read siblings of its file that share its first and "
                       "last name parts (c35_..._policy), with their uses; not another suffix, prefix or an unread one",
                       sib == [{"name": "c35_ad_policy", "uses": ["m/p.gms:70", "m/p.gms:71"]}]
                       and anomalies_mod.siblings_read("c14_eq_key", sw) == [] and anomalies_mod.siblings_read("x", sw) == []))
        act = {"70_livestock": {"active": "fbask_jan16"}}
        au = anomalies_mod.active_uses(["modules/70_livestock/fbask_jan16/preloop.gms:19",
                                        "modules/70_livestock/fbask_jan16_sticky/preloop.gms:19",
                                        "modules/70_livestock/module.gms:3", "core/calculations.gms:5",
                                        "modules/99_unknown/r/x.gms:1"], act)
        sw2 = [{"name": "c70_feed_scen", "uses": anomalies_mod.active_uses(["modules/70_livestock/fbask_jan16_sticky/p.gms:1"], act)},
               {"name": "c70_cereal_scp_scen", "uses": []}]
        checks.append(("anomalies A4: a sibling's uses are those in the active realization (and outside realization "
                       "folders) only; a sibling read only in an inactive realization is not named",
                       au == ["modules/70_livestock/fbask_jan16/preloop.gms:19", "modules/70_livestock/module.gms:3",
                              "core/calculations.gms:5", "modules/99_unknown/r/x.gms:1"]
                       and anomalies_mod.siblings_read("c70_cereal_scp_scen", sw2) == []))
        with tempfile.TemporaryDirectory() as td4:
            r4 = Path(td4)
            _w(r4, "main.gms", "$include \"./modules/include.gms\"\n")
            _w(r4, "modules/include.gms", "$include \"./modules/70_livestock/module.gms\"\n")
            _w(r4, "modules/70_livestock/module.gms", "$include \"./modules/70_livestock/%livestock%/realization.gms\"\n")
            for real in ("fbask", "sticky"):
                _w(r4, f"modules/70_livestock/{real}/realization.gms",
                   f'$include "./modules/70_livestock/{real}/input.gms"\n$include "./modules/70_livestock/{real}/preloop.gms"\n')
                _w(r4, f"modules/70_livestock/{real}/input.gms",
                   "$setglobal c70_cereal_scp_scen  constant\n$setglobal c70_feed_scen  ssp2\n$setglobal c70_fish_scen  ssp2\n")
            _w(r4, "modules/70_livestock/fbask/preloop.gms", 'p70_x = f70_fish("%c70_fish_scen%");\n')
            _w(r4, "modules/70_livestock/sticky/preloop.gms",
               'p70_y = f70_feed("%c70_feed_scen%");\np70_x = f70_fish("%c70_fish_scen%");\n')
            a4b = {c["id"]: c["items"] for c in anomalies_mod.build(r4, {"70_livestock": {"active": "fbask"}}, {})["checks"]}
            cer = next((x for x in a4b.get("A4", []) if x["name"] == "c70_cereal_scp_scen"), {})
            checks.append(("anomalies A4 through build(): a never-expanded switch lists the sibling read in the active "
                           "realization with its active uses only, and not the sibling read only in an inactive one",
                           [x["name"] for x in a4b.get("A4", [])] == ["c70_cereal_scp_scen"]
                           and cer.get("siblings") == [{"name": "c70_fish_scen",
                                                        "uses": ["modules/70_livestock/fbask/preloop.gms:1"]}]))
        row = anomalies_mod.render({"stats": {}, "checks": [{"id": "A4", "title": "t", "count": 1, "items": [
            {"name": "c35_aolc_policy", "value": "npi", "where": "m/i.gms:9", "r_consumed": True, "siblings": sib}]}]})
        checks.append(("anomalies A4: the sibling row is a lead (check which switch or scalar the code reads), not a claim "
                       "that the GAMS code reads the sibling instead",
                       "a sibling of the same file is read in GAMS (in the active realization): `c35_ad_policy` at "
                       "m/p.gms:70, m/p.gms:71 - a lead, not a finding: check which switch or scalar the code reads" in row
                       and "may read that sibling instead" not in row))
        checks.append(("anomalies A5: unreferenced sets (unused14 + the clim14 fixture set)",
                       sorted(x["name"] for x in A["A5"]) == ["clim14", "unused14"]))
        a6 = {x["key"]: x for x in A["A6"]}
        checks.append(("anomalies A6: branch value 3 undocumented for s14_grouped_b (the s35_forest_damage class)",
                       list(a6.get("s14_grouped_b", {}).get("undocumented", {})) == ["3"]))
        a7 = {x["key"]: x for x in A["A7"]}
        checks.append(("anomalies A7: documented option not a set member (finding-7 class)",
                       a7.get("c14_scen", {}).get("documented_options_not_members") == ["ghost_opt"] and a7["c14_scen"]["current_is_member"]))
        checks.append(("anomalies A7: usage under a $ifthen guard on the same key is NOT flagged", "c14_guarded" not in a7))
        checks.append(("anomalies A8: cfg-vs-code drift gate empty on an equal fixture", A["A8"] == []))
        checks.append(("anomalies A9/A10: ghost dir + dead phase file carried over",
                       [x["dir"] for x in A["A9"]] == ["ghost_dir"] and [x["file"] for x in A["A10"]] == ["modules/14_yields/real_a/nl_fix.gms"]))
        # --- class 1 (A11-A16): each catches its planted instance and skips its near miss ---
        U = {c["id"]: c.get("unresolved") for c in an["checks"]}
        a11 = {(x["where"], x["value"]) for x in A["A11"]}
        checks.append(("anomalies A11: a script (`=`, under start/extra/), a literal loop vector, a conditional value and a scenario column set a realization the tree lacks (a ghost dir is not one)",
                       a11 - {("scripts/start/extra/test_x.R:13", "real_if_gone_jun19"),
                              ("scripts/start/extra/test_x.R:15", "real_brace_gone_jul19"),
                              ("scripts/start/extra/test_x.R:23", "real_oneline_loop_gone_jan01"),
                              ("scripts/start/extra/test_x.R:27", "real_nextline_gone_jan01"),
                              ("scripts/start/extra/test_x.R:29", "real_else_gone_jan01"),
                              ("scripts/start/extra/test_x.R:33", "real_after_scen_gone_jan01"),
                              ("scripts/start/extra/test_x.R:35", "real_after_value_gone_jan01"),
                              ("scripts/start/extra/test_x.R:36", "real_semi_cut_gone_jan01"),
                              ("scripts/start/extra/test_x.R:37", "real_after_escape_gone_jan01"),
                              ("scripts/start/extra/test_x.R:39", "real_after_apostrophe_gone_jan01")}
                       == {("scripts/start/extra/test_x.R:1", "real_gone_jan20"),
                               ("scripts/start/extra/test_x.R:5", "real_loop_gone_feb21"),
                               ("scripts/start/extra/test_x.R:12", "real_cond_gone_apr22"),
                               ("config/projects/scenario_config_x.csv column Y", "ghost_dir")}))
        checks.append(("anomalies A11: a `cfg$gms` assignment after `if (...)` or `{` on a line is read (LOW-3)",
                       ("scripts/start/extra/test_x.R:13", "real_if_gone_jun19") in a11
                       and ("scripts/start/extra/test_x.R:15", "real_brace_gone_jul19") in a11))
        checks.append(("anomalies A11 NEGATIVE CONTROL: text inside a string (one that opened on an earlier line, or after a quoted `;`) "
                       "and a `==` comparison are not assignments",
                       not any("real_str" in v or "real_cmp" in v for _, v in a11)
                       and not any("real_str" in u["value"] or "real_cmp" in u["value"] for u in U["A11"])))
        checks.append(("anomalies A11: every candidate of a conditional value is checked (the missing one is second) and tagged conditional",
                       [(x["value"], x["conditional"]) for x in A["A11"] if x["where"] == "scripts/start/extra/test_x.R:12"]
                       == [("real_cond_gone_apr22", True)]))
        lp11 = [x for x in A["A11"] if x["where"] == "scripts/start/extra/test_x.R:5"]
        checks.append(("anomalies A11: a loop element is tagged `loop` with its vector, not `conditional`",
                       len(lp11) == 1 and lp11[0]["loop"] is True and lp11[0]["conditional"] is False
                       and lp11[0]["varies_over"] == '"real_b", "real_loop_gone_feb21"'
                       and all(x["loop"] is False for x in A["A11"]
                               if x["where"] not in ("scripts/start/extra/test_x.R:5", "scripts/start/extra/test_x.R:23",
                                                     "scripts/start/extra/test_x.R:27"))))
        checks.append(("anomalies A11: a loop element is checked inside a brace-less body, on the header's line or the next",
                       [(x["value"], x["loop"]) for x in A["A11"] if x["where"] == "scripts/start/extra/test_x.R:23"]
                       == [("real_oneline_loop_gone_jan01", True)]
                       and [(x["value"], x["loop"]) for x in A["A11"] if x["where"] == "scripts/start/extra/test_x.R:27"]
                       == [("real_nextline_gone_jan01", True)]))
        x22 = [a for a in sc["scripts/start/extra/test_x.R"]["gms_assignments"] if a["line"] == 22]
        checks.append(("anomalies A11 NEAR MISS (fix-audit MEDIUM-1): a loop variable used after its loop's body - reassigned "
                       "(resolved to that value), after the `}` or after the `;` of a brace-less body on the same line, or on "
                       "the line after a brace-less body - "
                       "carries no loop vector and yields no A11 item",
                       not any(v in ("real_stale_loop_gone_jan01", "real_after_body_gone_jan01", "real_after_semi_gone_jan01")
                               for _, v in a11)
                       and x22 == [{"line": 22, "key": "yields", "value": '"real_a"', "resolved_from": "tc14"}]
                       and [(u["where"], u["value"], "varies_over" in u) for u in U["A11"][2:]]
                       == [("scripts/start/extra/test_x.R:24", "unresolved:yc", False),
                           ("scripts/start/extra/test_x.R:25", "unresolved:yd", False),
                           ("scripts/start/extra/test_x.R:28", "unresolved:ye", False),
                           ("scripts/start/extra/test_x.R:30", 'if (z) "real_b" else "real_ifexpr_gone_jan01"', False)]))
        tx = sc["scripts/start/extra/test_x.R"]["gms_assignments"]
        checks.append(("runscripts: a one-line `if (...) <assign> else <assign>` is two assignments, the first value cut at the `else` (fix-audit LOW-3a)",
                       [(a["key"], a["value"]) for a in tx if a["line"] == 29]
                       == [("yields", '"real_b"'), ("yields", '"real_else_gone_jan01"')]
                       and ("scripts/start/extra/test_x.R:29", "real_else_gone_jan01") in a11))
        checks.append(("runscripts NEAR MISS: in `cfg$gms$x <- if (c) \"a\" else \"b\"` the `else` belongs to the value (one assignment, value whole)",
                       [(a["key"], a["value"]) for a in tx if a["line"] == 30]
                       == [("yields", 'if (z) "real_b" else "real_ifexpr_gone_jan01"')]
                       and not any(v == "real_ifexpr_gone_jan01" for _, v in a11)))
        checks.append(("runscripts: an assignment on the last line of a multi-line setScenario or value, after its `;`, is read (fix-audit LOW-3b)",
                       ("scripts/start/extra/test_x.R:33", "real_after_scen_gone_jan01") in a11
                       and ("scripts/start/extra/test_x.R:35", "real_after_value_gone_jan01") in a11
                       and {"line": 33, "key": "yields", "value": '"real_after_scen_gone_jan01"'} in tx
                       and [c["columns"] for c in sc["scripts/start/extra/test_x.R"]["setScenario"] if c["line"] == 31] == [["SSP2", "NDC"]]))
        checks.append(("runscripts NEAR MISS: the multi-line value ends at its `;` (it does not swallow the next assignment), and the "
                       "continuation lines' own text is no assignment",
                       [(a["line"], a["key"], a["value"]) for a in tx if a["line"] in (31, 32, 34, 35)]
                       == [(34, "optimization", '"lp_y"'), (34, "c14_after", 'c("a", "b")'), (35, "yields", '"real_after_value_gone_jan01"')]))
        checks.append(("anomalies A11 NEGATIVE CONTROL: existing alternatives (lp_y in a script, real_b in a column and as a loop element) not flagged; "
                       "a variable value and a loop over a variable are unresolved, not findings, and the loop's vector is carried",
                       not any(v in ("lp_y", "real_b") for _, v in a11)
                       and [u["where"] for u in U["A11"]][:2] == ["scripts/start/extra/test_x.R:3", "scripts/start/extra/test_x.R:8"]
                       and "varies_over" not in U["A11"][0] and U["A11"][1].get("varies_over") == "yld_list"))
        checks.append(("anomalies A12: month-suffixed names in cfg comments that name no realization (a `_mar19` and a `_sep19`), with their keys",
                       [(x["where"], x["token"], x["key"]) for x in A["A12"]]
                       == [("config/default.cfg:4", "real_old_mar19", "cfg$gms$yields"),
                           ("config/default.cfg:26", "nlp_x_sep19", "cfg$gms$optimization")]))
        checks.append(("anomalies A12 NEGATIVE CONTROL: a stale-looking token in the CODE part of a commented line (`run_old_may18`) is not scanned",
                       not any(x["token"] == "run_old_may18" for x in A["A12"])))
        checks.append(("anomalies A12 NEGATIVE CONTROL: an existing month-suffixed realization of another module (nlp_old_jan20) is not flagged",
                       not any(x["token"] == "nlp_old_jan20" for x in A["A12"])))
        checks.append(("anomalies A13: a column whose cellular archive is rev1.1 against default.cfg rev1.2",
                       [(x["where"], [(d["slot"], d["revision"], d["default_revision"]) for d in x["slots"]]) for x in A["A13"]
                        if x["file"] == "config/projects/scenario_config_x.csv"]
                       == [("config/projects/scenario_config_x.csv column Y", [("cellular", "rev1.1", "rev1.2")])]))
        a13f = {x["column"]: [(d["slot"], d["revision"]) for d in x["slots"]] for x in A["A13"]
                if x["file"] == "config/projects/scenario_config_forms.csv"}
        checks.append(("anomalies A13: the `input$x`, `input[[\"x\"]]` and `cfg$input['x']` key forms are read (one older or newer revision each); "
                       "an `input$x` slot at the default's revision in the same column is not listed",
                       a13f == {"F1": [("cellular", "rev1.0")], "F2": [("regional", "rev0.9")], "F3": [("cellular", "rev1.3")]}))
        checks.append(("anomalies A13 NEGATIVE CONTROL: another archive of the same revision is not flagged; an archive with no revision is unresolved",
                       not any(x["column"] == "X" for x in A["A13"])
                       and [(u["where"], u["slot"]) for u in U["A13"]] == [("config/scenario_config.csv column NDC", "regional")]))
        a14 = {tuple(x["pair"]): x for x in A["A14"]}
        checks.append(("anomalies A14: kpr14/knpr14 of kall14 listed with a4 in neither and a2 in both",
                       a14.get(("kpr14", "knpr14"), {}).get("status") == "gap+overlap"
                       and a14[("kpr14", "knpr14")]["in_neither"] == ["a4"] and a14[("kpr14", "knpr14")]["in_both"] == ["a2"]))
        checks.append(("anomalies A14 NEGATIVE CONTROL: an exact partition is listed as OK; a negation name over another parent is not a pair",
                       a14.get(("k_trade14", "k_notrade14"), {}).get("status") == "OK" and ("kx14", "knx14") not in a14))
        checks.append(("anomalies A14: a case-variant pair (`kpl14`/`kNotpl14`, domain `kall14`/`Kall14`) is a pair, token `not`, an exact partition",
                       a14.get(("kpl14", "kNotpl14"), {}).get("status") == "OK" and a14[("kpl14", "kNotpl14")]["token"] == "not"
                       and a14[("kpl14", "kNotpl14")]["parent"] == "kall14"))
        checks.append(("anomalies A14: a pair reachable from two insertion points (`nox14`/`nonox14`) is listed once, with its gap",
                       sum(1 for x in A["A14"] if x["pair"] == ["nox14", "nonox14"]) == 1
                       and a14.get(("nox14", "nonox14"), {}).get("in_neither") == ["a4"]))
        checks.append(("anomalies A14: a `not` pair whose second set is declared over an alias of the parent is a pair (kfe14/knotfe14, a4 in neither, a3 in both)",
                       a14.get(("kfe14", "knotfe14"), {}).get("token") == "not" and a14[("kfe14", "knotfe14")]["parent"] == "kall14"
                       and a14[("kfe14", "knotfe14")]["in_neither"] == ["a4"] and a14[("kfe14", "knotfe14")]["in_both"] == ["a3"]))
        checks.append(("anomalies A14: a pair under a mixed-case parent names the parent as declared (`Kallm14`), an exact partition",
                       a14.get(("kmx14", "knmx14"), {}).get("parent") == "Kallm14" and a14[("kmx14", "knmx14")]["status"] == "OK"))
        checks.append(("anomalies A14 (fix-audit LOW-6): member labels that differ from the parent's only in case are members "
                       "(`A1`/`A4` in kcs14/kncs14 of kall14: an exact partition, nothing outside the parent); two active "
                       "definitions of kncs14 that differ only in label case are one definition, not an unresolved pair",
                       a14.get(("kcs14", "kncs14"), {}).get("status") == "OK" and a14[("kcs14", "kncs14")]["in_neither"] == []
                       and a14[("kcs14", "kncs14")]["outside_parent"] == []))
        checks.append(("anomalies A14: labels compared case-insensitively, shown as declared - in neither / in both in the parent's "
                       "spelling (Wd / Wb), outside in the subset's (Zz9); NEAR MISS: a real outsider stays outside",
                       a14.get(("kcm14", "kncm14"), {}).get("status") == "gap+overlap"
                       and a14[("kcm14", "kncm14")]["in_neither"] == ["Wd"] and a14[("kcm14", "kncm14")]["in_both"] == ["Wb"]
                       and a14[("kcm14", "kncm14")]["outside_parent"] == ["Zz9"]))
        checks.append(("anomalies A14: exactly the 8 planted pairs, nothing else (no unresolved pair)",
                       sorted(a14) == sorted([("kpr14", "knpr14"), ("k_trade14", "k_notrade14"), ("kpl14", "kNotpl14"),
                                              ("nox14", "nonox14"), ("kfe14", "knotfe14"), ("kmx14", "knmx14"),
                                              ("kcs14", "kncs14"), ("kcm14", "kncm14")])
                       and len(A["A14"]) == 8 and U["A14"] == []))
        checks.append(("anomalies A15: `m_year(t) = 2020` and `m_year(t2) eq sm_fix_SSP2` found, with index and right-hand side",
                       [(x["where"], [(t["index"], t["rhs"]) for t in x["tests"]]) for x in A["A15"]]
                       == [("modules/14_yields/real_a/presolve.gms:12", [("t", "2020")]),
                           ("modules/14_yields/real_a/presolve.gms:13", [("t2", "sm_fix_SSP2")]),
                           ("modules/14_yields/real_a/presolve.gms:28", [("t", "2030")]),
                           ("modules/14_yields/real_a/presolve.gms:35", [("t_all", "m_year(t)")]),
                           ("modules/14_yields/real_a/presolve.gms:36", [("t", "(j2)")]),
                           ("modules/14_yields/real_a/presolve.gms:46", [("t", 'm_year("y2020")')]),
                           ("modules/14_yields/real_a/presolve.gms:47", [("t2", "m_year( t_all )")]),
                           ("modules/14_yields/real_a/presolve.gms:48", [("t", "2020"), ("t2", "m_year(t)")]),
                           ("modules/14_yields/real_a/presolve.gms:49", [("t", "pm_year(t)")])]))
        checks.append(("anomalies A15: a line with one value test and one set-mapping test is an item of kind value (set-mapping only when every test is)",
                       [(x["kind"], [t["kind"] for t in x["tests"]]) for x in A["A15"] if x["where"] == "modules/14_yields/real_a/presolve.gms:48"]
                       == [("value", ["value", "set-mapping"])]))
        checks.append(("anomalies A15 NEAR MISS: `pm_year(t)` on the right (a longer name ending in m_year) is no m_year call: kind value",
                       [(x["kind"], [t["kind"] for t in x["tests"]]) for x in A["A15"] if x["where"] == "modules/14_yields/real_a/presolve.gms:49"]
                       == [("value", ["value"])]))
        checks.append(("anomalies A15 (fix-audit LOW-4): `m_year(t) = m_year(\"y2020\")` is kind value (a quoted argument is one fixed year); "
                       "NEAR MISS `m_year(t2) = m_year( t_all )` (an unquoted identifier) stays set-mapping",
                       [(x["kind"], [t["kind"] for t in x["tests"]]) for w, x in
                        sorted((x["where"], x) for x in A["A15"]) if w.endswith((":46", ":47")) and "presolve" in w]
                       == [("value", ["value"]), ("set-mapping", ["set-mapping"])]))
        checks.append(("anomalies A15 NEGATIVE CONTROL: `>=`, `<>` and a column-0 comment are not exact-year tests",
                       not any(x["where"].endswith((":14", ":15", ":16")) for x in A["A15"] if "presolve" in x["where"])))
        a15 = {x["where"]: x for x in A["A15"]}
        checks.append(("anomalies A15: `M_YEAR(t) EQ 2030` is found (GAMS is case-insensitive)",
                       [(t["index"], t["rhs"]) for t in a15.get("modules/14_yields/real_a/presolve.gms:28", {}).get("tests", [])] == [("t", "2030")]))
        checks.append(("anomalies A15 NEGATIVE CONTROL: `m_year(t) =e= 2030` is not an exact-year test",
                       "modules/14_yields/real_a/presolve.gms:29" not in a15))
        checks.append(("anomalies A15 NEGATIVE CONTROL: `pm_year(t) = 2020` (a longer name ending in m_year) is not an exact-year test",
                       "modules/14_yields/real_a/presolve.gms:34" not in a15))
        checks.append(("anomalies A15: `m_year(t_all) = m_year(t)` and `m_year(t) = (j2)` stay listed, tagged set-mapping (test and item)",
                       [(t["index"], t["rhs"], t["kind"]) for t in a15.get("modules/14_yields/real_a/presolve.gms:35", {}).get("tests", [])]
                       == [("t_all", "m_year(t)", "set-mapping")]
                       and a15["modules/14_yields/real_a/presolve.gms:35"]["kind"] == "set-mapping"
                       and [t["kind"] for t in a15.get("modules/14_yields/real_a/presolve.gms:36", {}).get("tests", [])] == ["set-mapping"]
                       and a15["modules/14_yields/real_a/presolve.gms:36"]["kind"] == "set-mapping"))
        checks.append(("anomalies A15 NEGATIVE CONTROL: a number and a scalar name (sm_fix_SSP2, not a set) are kind value",
                       [(x["kind"], [t["kind"] for t in x["tests"]]) for w, x in a15.items()
                        if w.endswith((":12", ":13", ":28")) and "presolve" in w] == [("value", ["value"])] * 3))
        an15 = [c for c in an["checks"] if c["id"] == "A15"][0]
        checks.append(("anomalies A15: the class title limits its never-fires claim to number/scalar right-hand sides, and the report marks set-mapping tests",
                       "set-mapping" in an15["title"] and "number or scalar" in an15["title"]
                       and "`m_year(t_all) = m_year(t)` (set-mapping)" in (out1 / "anomaly_report.md").read_text(encoding="utf-8")))
        a16 = {x["where"]: x for x in A["A16"]}
        checks.append(("anomalies A16: abort in an if block (guard, displayed symbol), abort$(...) (own condition), abort.noerror in an alternative",
                       a16.get("modules/14_yields/real_a/presolve.gms:18", {}).get("guard") == "if (s14_nokey = 9)"
                       and a16["modules/14_yields/real_a/presolve.gms:18"]["display"] == "pm_x"
                       and a16.get("modules/14_yields/real_a/presolve.gms:20", {}).get("condition") == "$(card(j) = 0)"
                       and a16["modules/14_yields/real_a/presolve.gms:20"]["guard"] == ""
                       and a16.get("modules/80_optimization/nlp_old_jan20/solve.gms:2", {}).get("noerror") is True
                       and a16["modules/80_optimization/nlp_old_jan20/solve.gms:2"]["status"] == "alternative"))
        checks.append(("anomalies A16: an abort that is the first statement of a repeat (glued to `repeat(`) is found, "
                       "with its own condition and the repeat as its guard",
                       a16.get("modules/14_yields/real_a/presolve.gms:25", {}).get("condition") == "$(s14_nokey < 0)"
                       and a16["modules/14_yields/real_a/presolve.gms:25"]["guard"] == "repeat"
                       and a16["modules/14_yields/real_a/presolve.gms:25"]["message"] == "planted abort, first statement of a repeat"))
        checks.append(("anomalies A16: an upper-case `Abort` is an abort site, with its guard",
                       a16.get("modules/14_yields/real_a/presolve.gms:31", {}).get("message") == "planted upper-case Abort"
                       and a16["modules/14_yields/real_a/presolve.gms:31"]["guard"] == "if (s14_nokey = 8)"
                       and a16["modules/14_yields/real_a/presolve.gms:31"]["noerror"] is False))
        checks.append(("anomalies A16: `abort.noError` is a noerror abort whose message is its string, with nothing displayed",
                       a16.get("modules/14_yields/real_a/presolve.gms:33", {}).get("noerror") is True
                       and a16["modules/14_yields/real_a/presolve.gms:33"]["message"] == "planted mixed-case noerror"
                       and a16["modules/14_yields/real_a/presolve.gms:33"]["display"] == ""))
        checks.append(("anomalies A16: aborts in a bare repeat inside an if (the first statement, behind a block header glued "
                       "to `repeat`; one after that block) carry the if and the repeat; one after `until ...;` carries the if only",
                       a16.get("modules/14_yields/real_a/presolve.gms:40", {}).get("guard")
                       == "if (s14_nokey < -3); repeat; if (s14_nokey < -4)"
                       and a16.get("modules/14_yields/real_a/presolve.gms:42", {}).get("guard") == "if (s14_nokey < -3); repeat"
                       and a16["modules/14_yields/real_a/presolve.gms:42"]["condition"] == "$(s14_nokey < -5)"
                       and a16.get("modules/14_yields/real_a/presolve.gms:44", {}).get("guard") == "if (s14_nokey < -3)"))
        checks.append(("anomalies A16 NEGATIVE CONTROL: a commented abort, `display \"do not abort\"` and compile-time $abort are not abort sites "
                       "(9 = the 3 planted, the repeat one, `Abort`, `abort.noError` and the 3 around a bare repeat)",
                       len(A["A16"]) == 9))
        an_md = (out1 / "anomaly_report.md").read_text(encoding="utf-8")
        checks.append(("anomalies: A11-A16 rendered, with their unresolved lists",
                       all(f"## A{k} - " in an_md for k in range(11, 17)) and "Unresolved (6;" in an_md
                       and "(one element of a loop over" in an_md
                       and an["unresolved"] == {"A11": 6, "A13": 1, "A14": 0}))


DECL_FIXTURE = """sets
  ctry_a(iso) countries a
                    / AAA,BBB,
                      CCC,DDD /
;

$ifthen "%c_x%" == "all" foo(k) = yes;
$endif

table fm_after_set(t_all,j) Area after a multi-line set (mio. ha)
$ondelim
$include "./modules/30_x/real/input/f.cs3"
$offdelim
;

parameter fm_slash_alone(h) Parameter with the slash on its own line (1)
/
$ondelim
$include "./modules/13_x/input/fm.cs4"
$offdelim
/;

parameter p_inline(k) Inline data over two lines (1)
/ a 1,
  b 2 /;

scalar s_last Scalar after all of them (1) / 3 /;
"""


def regression_checks(checks: list) -> None:
    """Defects found by the 2026-10-12 plan validation, each reproduced here before its fix."""
    from gams_index import symbols
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _w(root, "modules/30_x/real/input.gms", DECL_FIXTURE)
        got = {d["name"]: d for d in symbols.parse_declarations(root / "modules/30_x/real/input.gms", root)}
        checks.append(("declarations: a declaration after a multi-line set member list is kept "
                       "(was dropped: the fm_croparea class)", got.get("fm_after_set", {}).get("kind") == "table"))
        checks.append(("declarations: a parameter whose data slash stands alone on the next line is kept, and so is "
                       "the declaration after it (the fm_tau1995 class)",
                       got.get("fm_slash_alone", {}).get("kind") == "parameter"
                       and got.get("s_last", {}).get("default") == "3"))
        checks.append(("declarations NEGATIVE CONTROL: data rows and set members are not symbols",
                       sorted(got) == ["fm_after_set", "fm_slash_alone", "p_inline", "s_last"]))
    from gams_index import common, rolemap
    with tempfile.TemporaryDirectory() as td:
        said = rolemap.render({"whole": {"vm_x": {"declared_in": "50", "read_by": ["51"]}}, "slices": {}, "stats": {"variables": 1, "sliced": 0}})
        hdr = said.split("\n")[2]
        checks.append(("role map: a variable that only an inequality sets is not called exogenous", "exogenous" not in said
                       and "populated by: no module by an `=e=` equation, an assignment or .fx (an input file, or chosen by the solver)" in said))
        checks.append(("role map: the header counts only .fx among attribute writes as POPULATED (was: '.fx/.l', H5-10)",
                       "via .fx;" in hdr and ".fx/.l" not in hdr and "a .l, .lo or .up write is not counted" in hdr))
        rules = {"vm_aa(i) = pm_bb(i);": "vm_aa|pm_bb", "vm_aa.fx(i) = pm_bb(i);": "vm_aa|pm_bb",
                 "vm_aa.up(i) = pm_bb(i);": "|pm_bb", "vm_aa.l(i) = vm_aa.up(i);": "|vm_aa", "vm_aa.scale(i) = 1;": "|",
                 "pm_bb(i)$(vm_aa.l(i) > 0) = 1;": "pm_bb|vm_aa", "pm_bb(i)$(pm_bb(i) < 1) = 1;": "pm_bb|pm_bb",
                 "q1_x(i) .. vm_aa(i) =e= vm_cc(i);": "vm_aa|vm_cc", "q1_x(i) .. vm_aa(i) =l= vm_cc(i);": "|vm_aa vm_cc",
                 "q1_x(i) .. sum(j, vm_aa(i,j)) =e= pm_bb(i);": "vm_aa|pm_bb",
                 "q1_x(i) .. sum(j, vm_aa(i,j) * pm_bb(i)) =e= 1;": "vm_aa|pm_bb",
                 "q1_x(i) .. sum(j, vm_aa(i,j) * v1_y(j)) =e= 1;": "|vm_aa",
                 "q1_x(i)$(pm_bb(i) > 0) .. v1_y(i) =e= vm_cc(i);": "|pm_bb vm_cc",
                 "q1_x(i) .. vm_aa(i,\"a\") =e= vm_aa(i,\"b\") * 2;": "vm_aa|vm_aa"}
        wrong = {t: got for t, want in rules.items()
                 if (got := "|".join(" ".join(sorted(x)) for x in rolemap.classify(t[:-1]))) != want}
        checks.append((f"role map: who fills and who reads, statement by statement{f' (wrong: {wrong})' if wrong else ''}", not wrong))
        mod = Path(td) / "modules" / "50_x"
        for sub in (".claude", "stale_dir/input", "real_a"):
            (mod / sub).mkdir(parents=True)
        (mod / "real_a" / "realization.gms").write_text("* r\n", encoding="utf-8")
        real, ghost = common.realization_dirs(mod)
        checks.append(("realizations: a dot-directory in a module folder is not a ghost realization "
                       "(a tool's `.claude` directory was reported as one)", ".claude" not in ghost))
        checks.append(("realizations POSITIVE CONTROL: a real stale directory is still reported",
                       ghost == ["stale_dir"] and real == ["real_a"]))
    # --- build stamp, manifest, freshness check, floors ---
    with tempfile.TemporaryDirectory() as td:
        root, out = Path(td) / "tree", Path(td) / "idx"
        write_fixture(root)
        h0 = common.tree_state(root)["content_hash"]
        _w(root, "modules/14_yields/input/some_data.cs3", "1,2,3\n")
        _w(root, "modules/14_yields/.tool/cache.txt", "x\n")
        h1 = common.tree_state(root)["content_hash"]
        checks.append(("stamp NEGATIVE CONTROL: input data and dot-directories do not change the tree hash", h0 == h1))
        builder.build(root, out, sha="fixture")
        man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8")) if (out / "MANIFEST.json").is_file() else {}
        checks.append(("manifest: written with a tree hash, a generator version and one checksum per product file",
                       man.get("tree", {}).get("content_hash") == h1 and bool(man.get("generator_version"))
                       and len(man.get("files", {})) == 2 * len(builder.PRODUCTS)))
        checks.append(("freshness: an index just built is fresh", builder.check_index(out, root)[0] == "fresh"))
        first = sorted((root / "modules").rglob("*.gms"))[0]
        first.write_text(first.read_text(encoding="utf-8") + "\n* edited\n", encoding="utf-8")
        checks.append(("freshness: editing one model file makes the index stale (a commit hash alone did not: "
                       "two different builds carried the same stamp)", builder.check_index(out, root)[0] == "stale"))
        checks.append(("freshness: a directory without a manifest is missing, not fresh",
                       builder.check_index(Path(td) / "nowhere", root)[0] == "missing"))
        (out / "role_map.json").write_text("{}", encoding="utf-8")
        builder.build(root, Path(td) / "idx2", sha="fixture")
        (Path(td) / "idx2" / "role_map.json").write_text("{}", encoding="utf-8")
        checks.append(("freshness: a product file altered after the build is stale",
                       builder.check_index(Path(td) / "idx2", root)[0] == "stale"))
    good = {k: dict(v) for k, v in builder.FULL_TREE_FLOORS.items()}
    good["declarations_index"].update(census_missing=0, parse_warnings=0)
    checks.append(("floors NEGATIVE CONTROL: stats exactly at the floors pass", builder.expectation_violations(good) == []))
    bad = {k: dict(v) for k, v in good.items()}
    bad["role_map"]["variables"] = 0
    bad["declarations_index"]["census_missing"] = 2
    del bad["sets_index"]
    viol = builder.expectation_violations(bad)
    checks.append(("floors: an empty role map, a census miss and an unbuilt product are each reported",
                   len(viol) == 3 and any("role_map" in v for v in viol) and any("census_missing" in v for v in viol)
                   and any("sets_index" in v for v in viol)))
    review_checks(checks)


def review_checks(checks: list) -> None:
    """Added after an independent review reverted each repair in turn and found fourteen reversions the
    suite let through. One check per surviving reversion, plus the defects the review found."""
    import contextlib
    import io
    import subprocess
    from gams_index import common, rolemap, symbols
    quiet = contextlib.redirect_stderr(io.StringIO())
    with tempfile.TemporaryDirectory() as tds:
        td = Path(tds)
        # --- declarations: guarded one-liners, comma accidents, the unclosed-list warning, the cross-check ---
        g = td / "g"
        (g / "modules").mkdir(parents=True)
        _w(g, "core/declarations.gms",
           '$if "%c56_x%" == "coupling" table f56_coupling(t_all,i) Coupling prices (USD17MER per Mg)\n'
           '$if set c56_y $include "./x.gms"\n'
           'parameters\n p70_flag(i) Flag for regions (e.g., due to scavenging) (1)\n;\n'
           'parameter p_open(k) never closed (1) /\n a 1\n')
        acc: list = []
        warn: list = []
        f = g / "core" / "declarations.gms"
        got = {d["name"]: d for d in symbols.parse_declarations(f, g, warn, acc)}
        checks.append(("declarations: a `$if`-guarded one-line declaration is indexed and marked conditional "
                       "(was skipped with every `$` line: the coupling inputs)",
                       got.get("f56_coupling", {}).get("kind") == "table" and "coupling" in got["f56_coupling"].get("conditional", "")))
        checks.append(("declarations NEGATIVE CONTROL: `$if set <name> ...` is a test, not a declaration", "c56_y" not in got))
        checks.append(("declarations: a comma in a description is reported as an accidental declaration (`due`)",
                       [a["declared_by_accident"] for a in acc] == ["due"]))
        checks.append(("declarations: a list still open at the end of a file raises a parse warning", len(warn) == 1))
        checks.append(("cross-check sees the guarded declaration too", "f56_coupling" in symbols.head_census(f)))
        orig = symbols.parse_declarations
        symbols.parse_declarations = lambda *a, **k: []
        try:
            d = symbols.build(g, {})
        finally:
            symbols.parse_declarations = orig
        checks.append(("cross-check: a parser that returns nothing is reported, symbol by symbol",
                       d["stats"]["census_heads"] >= 2 and d["stats"]["census_missing"] == d["stats"]["census_heads"]))
        # --- the tree hash covers everything the generators read ---
        root = td / "t"
        write_fixture(root)

        def h() -> str:
            return common.tree_state(root)["content_hash"]
        base = h()
        moved = []
        for relp in ("core/sets.gms", "config/default.cfg", "scripts/start_functions.R", "main.gms"):
            q = root / relp
            old = q.read_text(encoding="utf-8") if q.is_file() else None
            _w(root, relp, (old or "") + "\n* edited\n")
            moved.append(h() != base)
            if old is None:
                q.unlink()
            else:
                q.write_text(old, encoding="utf-8")
        checks.append(("stamp: a change in core/, config/, scripts/ or main.gms each changes the tree hash", all(moved) and h() == base))
        f0 = sorted((root / "modules").rglob("*.gms"))[0]
        t0 = f0.read_text(encoding="utf-8")
        f0.write_text(t0[:-1] + ("X" if t0[-1:] != "X" else "Y"), encoding="utf-8")
        checks.append(("stamp: a change that keeps a file's size changes the tree hash", h() != base))
        f0.write_text(t0, encoding="utf-8")
        m0 = sorted(q for q in (root / "modules").iterdir() if q.is_dir())[0]
        (m0 / "new_empty_dir").mkdir()
        checks.append(("stamp: a new empty directory under a module changes the tree hash "
                       "(it is a ghost realization in two products)", h() != base))
        (m0 / "new_empty_dir").rmdir()
        # --- manifest and freshness ---
        out = td / "idx"
        builder.build(root, out, sha="fixture")
        mf = out / "MANIFEST.json"
        man = json.loads(mf.read_text(encoding="utf-8"))
        mf.write_text(json.dumps(dict(man, generator_version="0" * 16)), encoding="utf-8")
        checks.append(("freshness: a different generator version is stale", builder.check_index(out, root)[0] == "stale"))
        mf.write_text(json.dumps(dict(man, input=dict(man["input"], headers_digest="0"))), encoding="utf-8")
        checks.append(("freshness: different input headers are stale", builder.check_index(out, root)[0] == "stale"))
        (out / "retired_index.md").write_text("left over\n", encoding="utf-8")
        builder.build(root, out, sha="fixture")
        man = json.loads(mf.read_text(encoding="utf-8"))
        left = builder.check_index(out, root)
        (out / "retired_index.md").unlink()
        checks.append(("manifest: a leftover file in the output directory is not vouched for, and the index is stale while it is there",
                       "retired_index.md" not in man["files"] and len(man["files"]) == 2 * len(builder.PRODUCTS)
                       and left[0] == "stale" and "retired_index.md" in left[1] and builder.check_index(out, root)[0] == "fresh"))
        mf.write_text('{"cut sho', encoding="utf-8")
        checks.append(("freshness: a manifest that cannot be read is a missing index, not a crash",
                       builder.check_index(out, root)[0] == "missing"))
        builder.build(root, out, sha="fixture")
        checks.append(("manifest: written by rename, no temporary file left", not (out / ".MANIFEST.json.tmp").exists()
                       and builder.check_index(out, root)[0] == "fresh"))
        with quiet:
            builder.build(root, out, sha="fixture", products=["switch_index"])
        checks.append(("manifest: a partial build leaves no manifest", not mf.exists()))
        builder.build(root, out, sha="fixture")

        def boom(root, active, ctx):
            raise RuntimeError("planted failure")
        keep = rolemap.build
        rolemap.build = boom
        try:
            builder.build(root, out, sha="fixture")
            failed = False
        except RuntimeError:
            failed = True
        finally:
            rolemap.build = keep
        checks.append(("manifest: a rebuild that fails half-way removes the previous manifest", failed and not mf.exists()))
        # --- the command line ---
        bp = str(Path(builder.__file__).resolve())

        def cli(*args):
            return subprocess.run([sys.executable, "-I", bp, *args], capture_output=True, text=True)
        r = cli("--out", str(td / "c1"), "--gams-root", str(root), "--sha", "fixture")
        checks.append(("command line: floors are on by default; a rejected build exits 3 and leaves no manifest",
                       r.returncode == 3 and "REJECTED" in r.stderr and not (td / "c1" / "MANIFEST.json").exists()))
        r = cli("--out", str(td / "c2"), "--gams-root", str(root), "--sha", "fixture", "--expect", "none")
        checks.append(("command line NEGATIVE CONTROL: `--expect none` builds the same tree with exit 0 and a manifest",
                       r.returncode == 0 and (td / "c2" / "MANIFEST.json").is_file()))
        r = cli("--out", str(td / "c3"), "--gams-root", str(root))
        checks.append(("command line: a tree with no commit and no --sha is refused (exit 2)", r.returncode == 2 and "--sha" in r.stderr))
        r = cli("--out", str(td / "c4"), "--gams-root", str(td / "nowhere"))
        checks.append(("command line: a missing tree is refused with a message, not a traceback",
                       r.returncode == 2 and "Traceback" not in r.stderr))
        # --- collapse detection ---
        checks.append(("drop: a count that fell by more than a tenth since the previous build is reported",
                       len(builder.drop_violations({"role_map": {"variables": 100}}, {"role_map": {"variables": 139}})) == 1))
        checks.append(("drop NEGATIVE CONTROL: ordinary change is not",
                       builder.drop_violations({"role_map": {"variables": 135}}, {"role_map": {"variables": 139}}) == []
                       and builder.drop_violations({"role_map": {"variables": 1}}, None) == []))
        checks.append(("structure: a tree without core/ is reported", any("core/sets.gms" in v for v in builder.structure_violations(td / "nowhere"))))
        # --- the pinned runner itself ---
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main_pinned(root)
        checks.append(("pinned runner: off the pinned commit it does not run and does not return 0", rc == 4 and "NOT RUN" in buf.getvalue()))
        SKIPPED.append("planted group")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            _report([("a", True)], "test")
        SKIPPED.pop()
        checks.append(("report: a skipped group is printed and counted, never dropped",
                       "SKIP planted group" in buf.getvalue() and "1 group(s) skipped" in buf.getvalue()))


PIN_SHA = "2c02843eccd8483e0a5617864213c711c3dcd5de"   # the MAgPIE commit the pinned checks describe
SKIPPED: list[str] = []   # groups that could not run; reported, never counted as passes


def real_tree_checks(checks: list, root: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "o"
        _, ctx, active, _ = builder.build_ctx(root, out)
        sw = _load(out, "switch_index")
        by = {e["key"]: e for e in sw["entries"]}
        s14 = {s["where"]: s for s in by["s14_yld_past_switch"]["sites"]}
        checks.append(("real: s14_yld_past_switch live read at managementcalib_aug19/equations.gms:39 [active]",
                       s14.get("modules/14_yields/managementcalib_aug19/equations.gms:39", {}).get("tag") == "active"))
        checks.append(("real: s29_snv_shr_noselect carries the group comment (default.cfg:839-840)",
                       "all other countries" in " ".join(by["s29_snv_shr_noselect"]["comment_before"])))
        checks.append(("real: c09_gdp_scenario carries its options block below",
                       "options" in " ".join(by["c09_gdp_scenario"]["comment_after"]).lower()))
        checks.append(("real: `=`-assigned c35_shock_scenario present", "c35_shock_scenario" in by))
        checks.append(("real: exactly Check 38's three dead keys",
                       sorted(sw["dead_keys"]) == ["s21_trade_bal_damper", "s52_plantation_threshold",
                                                   "s70_feed_subst_functional_form"]))
        checks.append(("real: prefix-less c56_carbon_stock_pricing flagged",
                       any(b["name"] == "c56_carbon_stock_pricing" for b in sw["bare_assignments"])))
        checks.append(("real: s52_growingstock_calib listed as no-cfg-key switch",
                       any(x["name"] == "s52_growingstock_calib" for x in sw["no_cfg_key_switches"])))
        d = lambda k: by[k]["declaration"]
        checks.append(("real: sm_fix_SSP2 resolves as an active scalar in 09_drivers",
                       d("sm_fix_SSP2")["form"] == "scalar" and d("sm_fix_SSP2")["tag"] == "active"
                       and d("sm_fix_SSP2")["where"].startswith("modules/09_drivers/aug17/input.gms")))
        checks.append(("real: policy_countries29 resolves as a set", d("policy_countries29")["form"] == "set"))
        checks.append(("real: s62_include_bioplastic (keyword-on-line one-liner) resolves as scalar / 1 /",
                       d("s62_include_bioplastic")["form"] == "scalar" and d("s62_include_bioplastic")["value"] == "1"))
        checks.append(("real: c30_rotation_rules is a $setglobal in an INACTIVE realization, not dead",
                       d("c30_rotation_rules")["form"] == "setglobal" and d("c30_rotation_rules")["tag"] == "inactive"))
        checks.append(("real: c80_nlp_solver = read but never declared (new anomaly class)",
                       "c80_nlp_solver" in sw["undeclared_reads"] and "c80_nlp_solver" not in sw["dead_keys"]))
        checks.append(("real: s_use_gdx resolves as a core scalar in main.gms",
                       d("s_use_gdx")["form"] == "scalar" and d("s_use_gdx")["where"].startswith("main.gms")))
        ri = _load(out, "realization_index")
        rows = {r["module"]: r for r in ri["rows"]}
        have_inputs = (root / "modules" / "10_land" / "input" / "avl_land_t.cs3").is_file()
        checks.append(("real: 59_som alternatives = static_jan19 only; cellpool_aug16 never an alternative"
                       + ("" if have_inputs else " (no inputs downloaded: ghost dirs absent by construction)"),
                       rows["59_som"]["alternatives"] == ["static_jan19"]
                       and (rows["59_som"]["ghost_dirs"] == ["cellpool_aug16"] if have_inputs else rows["59_som"]["ghost_dirs"] == [])))
        checks.append(("real: 44_biodiversity bii_target_apr24 never an alternative",
                       "bii_target_apr24" not in rows["44_biodiversity"]["alternatives"]
                       and (not have_inputs or "bii_target_apr24" in rows["44_biodiversity"]["ghost_dirs"])))
        checks.append(("real: clcl (45_climate) members carry no description fragments (quoted-comma fix)",
                       not any(m in ("wet", "dry", "dry-summer") for x in _load(out, "sets_index")["static"]
                               if x["name"] == "clcl" for m in x["members"])))
        checks.append(("real: lp_nlp_apr17 batincludes nl_fix",
                       "nl_fix" in [h["phase"] for h in ri["optimization_phases"].get("80_optimization/lp_nlp_apr17", [])]))
        checks.append(("real: 14_yields nl_fix.gms is a dead phase file at default",
                       "modules/14_yields/managementcalib_aug19/nl_fix.gms" in [d["file"] for d in ri["dead_phase_files"]]))
        rstages = {p["phase"]: p["stage"] for p in ri["phase_sequence"]}
        checks.append(("real: start and preloop run before the time loop; presolve_ini, presolve and postsolve in it; "
                       "solve and intersolve inside the intersolve while",
                       all(rstages[k] == "before the time loop (once)" for k in ("input", "scaling", "start", "preloop"))
                       and rstages["sets"] == "before the time loop (compiled, not executed)"
                       and rstages["equations"] == "compiled; generated at each solve"
                       # 15_food's declarations.gms sets model attributes (m15_food_demand.solprint = 0;): executed
                       and rstages["declarations"] == "before the time loop (once)"
                       and all(rstages[k] == "in the time loop (each time step)" for k in ("presolve_ini", "presolve", "postsolve"))
                       and all(rstages[k].startswith("in the time loop, inside `while (sm_intersolve = 0")
                               for k in ("solve", "intersolve"))))
        checks.append(("real: phase sequence includes presolve_ini and intersolve",
                       {"presolve_ini", "intersolve"} <= {p["phase"] for p in ri["phase_sequence"]}))
        eq = _load(out, "equation_index")
        allq = {(f["file"], e["name"]): e for f in eq["files"] for e in f["equations"]}
        q56 = allq.get(("modules/56_ghg_policy/price_aug22/equations.gms", "q56_emis_pricing_co2"), {})
        checks.append(("real: 347 equations / 53 files", eq["stats"]["equations"] == 347 and eq["stats"]["files"] == 53))
        checks.append(("real: q56_emis_pricing_co2 body carries %c56_carbon_stock_pricing% (L2-3)",
                       "%c56_carbon_stock_pricing%" in q56.get("body", "")))
        gx = _load(out, "goxygen_extract")
        grep_total = sum(1 for f in list((root / "modules").glob("*/*/*.gms")) + list((root / "modules").glob("*/module.gms"))
                         for l in f.read_text(encoding="utf-8", errors="replace").splitlines() if l.startswith("*'"))
        got = sum(1 for m in gx["modules"] for x in m["module_gms"] if x["kind"] in ("doc", "code_start", "code_stop")) + \
            sum(1 for m in gx["modules"] for r in m["realizations"] for f in r["files"] for x in f["items"]
                if x["kind"] in ("doc", "code_start", "code_stop"))
        checks.append((f"real: goxygen extract accounts for every `*'` line ({got} == grep {grep_total})", got == grep_total))
        files15 = {f["file"] for m in gx["modules"] if m["module"] == "15_food" for r in m["realizations"] for f in r["files"]}
        checks.append(("real: 15_food exodietmacro.gms and intersolve.gms extracted (L1-6/L2-7/L5-4)",
                       {"modules/15_food/anthro_iso_jun22/exodietmacro.gms", "modules/15_food/anthro_iso_jun22/intersolve.gms"} <= files15))
        sy = _load(out, "declarations_index")
        allsy = {s["name"]: s for g in sy["groups"] if g["status"] != "alternative" for s in g["symbols"]}
        checks.append(("real: i29_snv_relocation_target (mio. ha) and s29_snv_shr_noselect (1) - the unit mix (L1-4)",
                       allsy.get("i29_snv_relocation_target", {}).get("unit") == "mio. ha"
                       and allsy.get("s29_snv_shr_noselect", {}).get("unit") == "1"))
        checks.append(("real: vm_tau declared over (j,tautype)", allsy.get("vm_tau", {}).get("domain") == "j,tautype"))
        bd = _load(out, "bounds_index")
        allb = [b for g in bd["groups"] for b in g["bounds"]]
        checks.append(("real: vm_lu_transitions.fx(j,\"primforest\",\"forestry\") at 10_land presolve.gms:13 (L2-8)",
                       any(b["variable"] == "vm_lu_transitions" and b["attr"] == "fx" and b["slice"] == 'j,"primforest","forestry"'
                           and b["where"] == "modules/10_land/landmatrix_dec18/presolve.gms:13" for b in allb)))
        checks.append(("real: $-conditioned bound statements captured (>= 5)",
                       sum(1 for b in allb if b["condition"]) >= 5))
        byw = {b["where"]: b for b in allb}
        tc = "modules/13_tc/endo_jan22/presolve.gms"
        checks.append(("real: 335 bound statements, 106 of them inside a run-time block",
                       len(allb) == 335 and sum(1 for b in allb if b["guard"]) == 106))
        checks.append(("real: 13_tc presolve.gms:13, the first statement after an if header, is listed with its guard",
                       byw.get(f"{tc}:13", {}).get("guard") == "if (sum(sameas(t_past,t),1) = 1 AND s13_ignore_tau_historical = 0)"
                       and byw.get(f"{tc}:16", {}).get("guard", "").startswith("else of if (sum(sameas(t_past,t),1) = 1")
                       and byw.get(f"{tc}:19", {}).get("guard") == ""))
        st = _load(out, "sets_index")
        byname = {x["name"]: x for x in st["static"]}
        checks.append(("real: j has 200 members from range syntax (L1-7)", len(byname.get("j", {}).get("members", [])) == 200))
        checks.append(("real: cell(i,j) rendered as 12 region -> cluster pairs", len(byname.get("cell", {}).get("pairs", [])) == 12))
        checks.append(("real: Stage A positive controls still hold (c_pools, ag_pools, ac, chap_par)",
                       byname.get("c_pools", {}).get("members") == ["vegc", "litc", "soilc"]
                       and byname.get("ag_pools", {}).get("members") == ["vegc", "litc"]
                       and byname.get("ac", {}).get("members", [])[:3] == ["ac0", "ac5", "ac10"]
                       and byname.get("chap_par", {}).get("members") == ["k", "m"]))
        dyn = {d["name"] for d in st["dynamic"]}
        checks.append(("real: dynamic sets include i2, j2, h2, ct, ac_est, ac_sub (L2-6)",
                       {"i2", "j2", "h2", "ct", "ac_est", "ac_sub"} <= dyn))
        an = _load(out, "anomaly_report")
        A = {c["id"]: c["items"] for c in an["checks"]}
        checks.append(("real A1: exactly Check 38's three dead keys, s70 with its near-miss",
                       sorted(x["key"] for x in A["A1"]) == ["s21_trade_bal_damper", "s52_plantation_threshold", "s70_feed_subst_functional_form"]
                       and any(x["key"] == "s70_feed_subst_functional_form" and "s70_subst_functional_form" in x["did_you_mean"] for x in A["A1"])))
        checks.append(("real A2/A3: c80_nlp_solver undeclared read; c56_carbon_stock_pricing bare",
                       [x["key"] for x in A["A2"]] == ["c80_nlp_solver"] and [x["name"] for x in A["A3"]] == ["c56_carbon_stock_pricing"]))
        checks.append(("real A4: c35_aolc_policy (R-consumed), c70_cereal_scp_scen, c70_foddr_scp_scen (L3-12)",
                       sorted(x["name"] for x in A["A4"]) == ["c35_aolc_policy", "c70_cereal_scp_scen", "c70_foddr_scp_scen"]
                       and all(x["r_consumed"] == (x["name"] == "c35_aolc_policy") for x in A["A4"])))
        aolc = next((x for x in A["A4"] if x["name"] == "c35_aolc_policy"), {})
        checks.append(("real A4: c35_aolc_policy names its read sibling c35_ad_policy, read at "
                       "modules/35_natveg/pot_forest_may24/preloop.gms:71 (the minimum other-land stock)",
                       any(s["name"] == "c35_ad_policy" and "modules/35_natveg/pot_forest_may24/preloop.gms:71" in s["uses"]
                           for s in aolc.get("siblings", []))))
        c70 = [x for x in A["A4"] if x["name"].startswith("c70_")]
        checks.append(("real A4: the c70_*_scp_scen rows list sibling uses in the active fbask_jan16 only, none in the "
                       "inactive fbask_jan16_sticky",
                       len(c70) == 2 and all(s["uses"] and all("/fbask_jan16/" in u for u in s["uses"])
                                             for x in c70 for s in x.get("siblings", []))))
        checks.append(("real A5: fadeoutscen15-class unreferenced sets found (>= 5)", len(A["A5"]) >= 5))
        checks.append(("real A6: s35_forest_damage option 3 undocumented (L3-4)",
                       any(x["key"] == "s35_forest_damage" and list(x["undocumented"]) == ["3"] for x in A["A6"])))
        checks.append(("real A7: c32_aff_bgp documents ann/djf/jja which are not bgp32 members (finding 7)",
                       any(x["key"] == "c32_aff_bgp" and x["sets"] == ["bgp32"] and {"ann", "djf", "jja"} <= set(x["documented_options_not_members"]) for x in A["A7"])))
        checks.append(("real A7 NEGATIVE CONTROL: the tree compiles at default, so no unguarded current value may be a non-member",
                       all(x["current_is_member"] for x in A["A7"])))
        checks.append(("real A8: 0 genuine cfg-vs-code disagreements (L3-8/L5-8 reconciled)", A["A8"] == []))
        checks.append(("real A9/A10: ghost dirs (2 with inputs, 0 without), 10 dead phase files",
                       len(A["A9"]) == (2 if have_inputs else 0) and len(A["A10"]) == 10))
        # 11 -> 14 (audit MEDIUM-1): duallayer.R loops tc over c("endo_jun18","exo") and trade over
        # c("exo","free_apr16","selfsuff_reduced","off"); every element is run, and endo_jun18,
        # free_apr16 and off are realizations the tree does not have. Unresolved 4 -> 2 (those two loops).
        checks.append(("real A11: 14 module keys set to a missing realization, test_n.R nitrogen = ipcc2006_sep16 among them, "
                       "and the 3 duallayer.R literal-loop elements (tc endo_jun18, trade free_apr16, trade off); 2 unresolved",
                       len(A["A11"]) == 14 and any(x["where"] == "scripts/start/extra/test_n.R:18" and x["value"] == "ipcc2006_sep16" for x in A["A11"])
                       and sorted((x["where"], x["value"]) for x in A["A11"] if x["loop"])
                       == [("scripts/start/projects/duallayer.R:37", "endo_jun18"), ("scripts/start/projects/duallayer.R:38", "free_apr16"),
                           ("scripts/start/projects/duallayer.R:38", "off")]
                       and an["unresolved"]["A11"] == 2))
        checks.append(("real A12: default.cfg comments 62, 398, 409, 1353, 1639 name no realization",
                       [int(x["where"].rsplit(":", 1)[1]) for x in A["A12"]] == [62, 398, 409, 1353, 1639]))
        checks.append(("real A13: 14 scenario columns set an older input revision (13 cellular rev4.131 - the expected 13 - plus el2 cellular rev4.126; FSEC also regional/validation)",
                       len(A["A13"]) == 14 and sum(1 for x in A["A13"] for d in x["slots"] if d["slot"] == "cellular" and d["revision"] == "rev4.131") == 13))
        p14 = {tuple(x["pair"]): x for x in A["A14"]}
        checks.append(("real A14: 6 pairs; kpr/knpr share oilcakes, k_conc53/k_noconc53 leave 9 of kall out, the other 4 partition",
                       len(p14) == 6 and p14[("kpr", "knpr")]["in_both"] == ["oilcakes"] and not p14[("kpr", "knpr")]["in_neither"]
                       and len(p14[("k_conc53", "k_noconc53")]["in_neither"]) == 9
                       and sum(1 for x in p14.values() if x["status"] == "OK") == 4))
        checks.append(("real A15: 24 exact-year lines, 7 on t/t2, 17 on t_all; one set-mapping (price_aug22 preloop.gms:107, m_year(t_all) = m_year(t)), still listed",
                       len(A["A15"]) == 24 and sum(1 for x in A["A15"] if x["tests"][0]["index"] in ("t", "t2")) == 7
                       and [x["where"] for x in A["A15"] if x["kind"] == "set-mapping"] == ["modules/56_ghg_policy/price_aug22/preloop.gms:107"]))
        checks.append(("real A16: 15 abort sites; bii_target preloop.gms:20 under if (s44_start_year <= sm_fix_SSP2)",
                       len(A["A16"]) == 15 and any(x["where"] == "modules/44_biodiversity/bii_target/preloop.gms:20"
                                                   and x["guard"] == "if (s44_start_year <= sm_fix_SSP2)" for x in A["A16"])))
        checks.append(("real A16/bounds: lp_nlp_apr17 solve.gms:92 abort and the vm_cost_glo bounds at :75/:78 carry both repeat loops (MEDIUM-3)",
                       any(x["where"] == "modules/80_optimization/lp_nlp_apr17/solve.gms:92"
                           and x["guard"] == "repeat; repeat; elseif (magpie.modelstat = 2), after if (magpie.modelstat = 1 or magpie.modelstat = 7)"
                           for x in A["A16"])
                       and [byw.get(f"modules/80_optimization/lp_nlp_apr17/solve.gms:{n}", {}).get("guard") for n in (75, 78)]
                       == ["repeat; repeat; if (magpie.modelstat=1 or magpie.modelstat = 7)"] * 2))
        rm = _load(out, "role_map")
        checks.append(("real role map: 139 variables; vm_carbon_stock urban slice populated by 34 (L2-9)",
                       rm["stats"]["variables"] == 139
                       and any('"urban"' in t for t in rm["slices"].get("vm_carbon_stock", {}).get("34", {}).get("POPULATE", []))))
        rs = _load(out, "runscript_layer")
        sc = {x["script"]: x for x in rs["scripts"]}
        ndc = [x["key"] for x in {c["file"]: c for c in rs["scenario_csvs"]}["config/scenario_config.csv"]["columns"]["NDC"]]
        checks.append(("real runscripts: 129 R files under scripts/ (49 before the extra/ repair), >= 298 setScenario calls, NDC column sets c32_aff_policy/c35_ad_policy/c35_aolc_policy",
                       rs["stats"]["scripts"] == 129 and rs["stats"]["setScenario_calls"] >= 298
                       and {"gms$c32_aff_policy", "gms$c35_ad_policy", "gms$c35_aolc_policy"} <= set(ndc)))
        allscen = {(s["script"], c["line"]): c for s in rs["scripts"] for c in s["setScenario"]}
        checks.append(("real runscripts: no scenario_config path is a column (64 calls carry one), emulator.R:111 is unresolved "
                       "with no columns, test_maccs.R:31 `scenario=ssp` is the variable ssp (LOW-3)",
                       not any(col.endswith(".csv") for c in allscen.values() for col in c["columns"])
                       and sum(1 for c in allscen.values() if c["scenario_config"]) == 64
                       and allscen.get(("scripts/start/extra/emulator.R", 111), {}).get("columns") == []
                       and len(allscen[("scripts/start/extra/emulator.R", 111)]["unresolved"]) == 1
                       and [v["name"] for v in allscen.get(("scripts/start/extra/test_maccs.R", 31), {}).get("variables", [])] == ["ssp"]
                       and rs["stats"]["setScenario_calls"] == 311 and rs["stats"]["gms_assignments"] == 1337))
        checks.append(("real runscripts: aff_bgp.R c32_aff_bgp resolves to one of {ann_bph, nobgp} (L4-7)",
                       any(a["key"] == "c32_aff_bgp" and "ann_bph" in a["value"] and "nobgp" in a["value"]
                           for a in sc.get("scripts/start/projects/aff_bgp.R", {}).get("gms_assignments", []))))
        checks.append(("real runscripts: scripts/start/extra/test_n.R line 18 nitrogen = ipcc2006_sep16 captured (A11 repair)",
                       {"key": "nitrogen", "line": 18, "value": '"ipcc2006_sep16"'}
                       in sc.get("scripts/start/extra/test_n.R", {}).get("gms_assignments", [])))
        inp = _load(out, "input_inventory")
        checks.append(("real inputs: revision parsed (regional rev4.*); >= 100 origin headers when inputs are present",
                       inp["input_revision"].get("regional", "").startswith("rev4")
                       and (inp["stats"]["with_origin"] >= 100 if have_inputs else inp["stats"]["present_on_disk"] == 0)))
        rg = _load(out, "regenerated_at_run_start")
        checks.append(("real regen: npi_ndc_aff_pol.cs3 + 4 writeSets + 2 write.magpie targets (L3-1)",
                       "modules/32_forestry/input/npi_ndc_aff_pol.cs3" in {x["path"] for x in rg["items"]} and rg["stats"]["files"] == 8))
        rcp = {x["path"].rsplit("/", 1)[-1]: x for x in rg["items"] if "write.magpie" in x["mechanism"]}
        rbio = rcp.get("reg.2ndgen_bioenergy_demand.csv", {})
        rghg = rcp.get("f56_pollutant_prices_coupling.cs3", {})
        checks.append(("real regen: the coupling files are written only when a REMIND report path is set "
                       "(start_functions.R:624; :624 with :629, or :637), both paths NA by default (default.cfg:2089, :1743)",
                       rbio.get("trigger") == ["scripts/start_functions.R:624"]
                       and rghg.get("trigger") == ["scripts/start_functions.R:624", "scripts/start_functions.R:629",
                                                   "scripts/start_functions.R:637"]
                       and rbio.get("default_run") is False and rghg.get("default_run") is False
                       and "default NA, config/default.cfg:2089" in rbio.get("mechanism", "")
                       and "default NA, config/default.cfg:1743" in rghg.get("mechanism", "")))
        rnpi = {x["path"]: x for x in rg["items"] if "npi_ndc" in x["path"]}
        raff = rnpi.get("modules/32_forestry/input/npi_ndc_aff_pol.cs3", {})
        rad = rnpi.get("modules/35_natveg/input/npi_ndc_ad_aolc_pol.cs3", {})
        checks.append(("real regen: one flag (start_functions.R:375-391, run at :434) for both NPI/NDC files; the affexp "
                       "and ndcdelay tests (:380, :382) read npi_ndc_aff_pol.cs3 only; written at start_npi_ndc.R:191 and :351",
                       all(x.get("trigger") == ["scripts/start_functions.R:375-391", "scripts/start_functions.R:434"]
                           for x in (raff, rad))
                       and [(c["column"], c["line"], c["file"]) for c in raff.get("condition", []) if c["kind"] == "missing"]
                           == [("affexp", 380, "modules/32_forestry/input/npi_ndc_aff_pol.cs3"),
                               ("ndcdelay", 382, "modules/32_forestry/input/npi_ndc_aff_pol.cs3")]
                       and sorted(c["switch"] for c in rad.get("condition", []) if c["kind"] == "zeros")
                           == ["c32_aff_policy", "c35_ad_policy", "c35_aolc_policy"]
                       and rad.get("where") == "scripts/npi_ndc/start_npi_ndc.R:191"
                       and raff.get("where") == "scripts/npi_ndc/start_npi_ndc.R:351"
                       and "none of them a missing-column test" in rad.get("mechanism", "")))
        # --- on-demand: input_columns on the real tree (needs the downloaded inputs) ---
        if (root / "modules" / "32_forestry" / "input" / "npi_ndc_aff_pol.cs3").is_file():
            ic = ondemand.input_columns(root, active, ctx)
            rows = {(r["name"], r["file"].rsplit("/", 1)[-1]): r for r in ic["rows"]}
            pol = rows.get(("f32_aff_pol", "npi_ndc_aff_pol.cs3"), {})
            checks.append(("real input_columns: 32_forestry npi_ndc_aff_pol.cs3 -> regenerated, lacking affexp + ndcdelay for pol32 (L3-1)",
                           pol.get("status") == "regenerated" and pol.get("missing_members") == ["affexp", "ndcdelay"]))
            checks.append(("real input_columns: 57_maccs PBL_2007/PBL_2019 includes skipped at c57_macc_version = PBL_2022",
                           [r["status"] for r in ic["rows"] if r["module"] == "57_maccs" and r["guard"]] == ["skipped"] * 4
                           and rows[("f57_maccs_n2o", "f57_maccs_n2o.cs3")]["guard_value"] == "PBL_2022"))
            checks.append(("real input_columns: f14_yld_ncp_report `$if exist`-guarded missing file classed as compile-safe",
                           rows.get(("f14_yld_ncp_report", "f14_yld_ncp_report.cs3"), {}).get("status") in ("missing_exist_guarded", "clean")))
            checks.append(("real input_columns: every include resolved (no unresolved guard, no static-set gap)",
                           ic["stats"]["guard_unresolved"] == 0 and ic["stats"]["set_not_static"] == 0))
        else:
            SKIPPED.append("pinned input_columns checks (input data not downloaded)")
        # --- on-demand: compile matrix, fixture-free, gated on a GAMS installation (2 compiles) ---
        gams = shutil.which("gams")
        cm = (ondemand.compile_matrix(root, active, ctx, gams=gams, cases=["80_optimization/lp_nlp_apr17"])
              if gams and have_inputs else None)
        if cm is not None and (cm["baseline"]["rc"] == 7 or not cm.get("gams_version")):
            # GAMS return code 7 is a licence error: the environment cannot compile, which is not a failure of the
            # tree or the generator (final audit 2026-10-26, LOW-5)
            SKIPPED.append(f"pinned compile-matrix checks (GAMS could not run here: rc {cm['baseline']['rc']}, "
                           f"version {cm.get('gams_version')})")
            cm = None
        if cm is not None:
            b = cm["baseline"]
            checks.append(("real compile: default baseline has no `$` markers (rc 0)", b["codes"] == {} and b["rc"] == 0))
            checks.append(("real compile: baseline STRAY NAME warning captured as BASELINE, not new",
                           any("STRAY NAME" in w for w in b["warnings"])))
            lp = {a["label"]: a for a in cm["alternatives"]}.get("80_optimization/lp_nlp_apr17", {})
            checks.append(("real compile: lp_nlp_apr17 introduces $171 with nl_fix.gms in an excerpt",
                           "171" in lp.get("new_codes", []) and any("nl_fix.gms" in (x["file"] or "") for x in lp.get("excerpts", []))
                           and not any("STRAY NAME" in w for w in lp.get("new_warnings", []))))
            checks.append(("real compile: (14_yields nl_fix.gms x lp_nlp_apr17) row attributed $171 from that compile",
                           any(r["file"].endswith("14_yields/managementcalib_aug19/nl_fix.gms") and r["codes"].get("171")
                               for r in cm["dead_phase_rows"])))
            checks.append(("real compile: excerpt locations are tree-relative (no absolute path, no `..`)",
                           all(x["file"] and not x["file"].startswith(("/", "..")) for x in lp.get("excerpts", []))))
            print(f"real compile: {cm['stats']['compiles']} compiles, {cm['stats']['wall_s_total']} s, GAMS {cm.get('gams_version')}")
        elif not gams:
            SKIPPED.append("pinned compile-matrix checks (gams not on PATH)")
        elif not have_inputs:
            SKIPPED.append("pinned compile-matrix checks (input data not downloaded: a compile needs them)")
        print("real-tree stats (new products):", json.dumps({k: _load(out, k)["stats"] for k in
              ("equation_index", "goxygen_extract", "declarations_index", "bounds_index", "sets_index",
               "runscript_layer", "input_inventory", "regenerated_at_run_start", "role_map", "anomaly_report")}))
        print("real-tree stats:", json.dumps({"switch_index": sw["stats"], "realization_index": ri["stats"]}))


def _report(checks: list, mode: str) -> int:
    fails = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"  {'ok  ' if ok else 'FAIL'} {n}")
    for g in SKIPPED:
        print(f"  SKIP {g}")
    print(f"selftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failure(s) / {len(checks)} checks, {mode}"
          f"{', ' + str(len(SKIPPED)) + ' group(s) skipped' if SKIPPED else ''})")
    return 1 if fails else 0


def bounds_block_checks(checks: list) -> None:
    """Bounds inside run-time blocks. The first statement of a block arrives glued to the block's
    header; before 2026-10-13 such a statement was dropped (58 of 330 on the pinned tree), and no
    bound carried the block it sits in."""
    from gams_index import bounds
    src = ("* a comment\n"
           "v1_a.fx(j) = 0;\n"                                   # 2  no block
           "if (s1_x = 1 AND m_year(t) > 2020,\n"                # 3
           "  v1_b.lo(j) = 1;\n"                                 # 4  first statement of the block
           "  v1_c.up(j)$(ord(j)=1) = 2;\n"                      # 5
           "elseif s1_x = 2,\n"                                  # 6
           "  v1_d.fx(j) = 3;\n"                                 # 7
           "Elseif (s1_x = 3),\n"                                # 8
           "  v1_e.fx(j) = 4;\n"                                 # 9
           "else\n"                                              # 10
           "  v1_f.l(j) = 5;\n"                                  # 11
           " if ((s1_y = 1),\n"                                  # 12 nested
           "  v1_g.fx(j) = sum(i, p(i));\n"                      # 13
           " );\n"                                               # 14
           "  v1_h.fx(j) = 6;\n"                                 # 15 back in the else branch
           ");\n"                                                # 16
           "v1_i.fx(j) = 7;\n"                                   # 17 no block again
           "loop(t2,\n"                                          # 18
           "  v1_j.l(j) = 8;\n"                                  # 19
           ");\n"                                                # 20
           "if(s1_z = 1, v1_k.fx(j) = max(0, 9));\n"             # 21 header, statement and close on one line
           "v1_l.up(j) = 10;\n"                                  # 22
           "$if \"%c1_s%\" == \"on\" v1_m.fx(j) = 11;\n"        # 23 compile time: not a run-time block
           "if (s1_r = 1,\n"                                     # 24
           "  repeat(\n"                                         # 25 a repeat inside an if
           "    v1_n.fx(j) = 12;\n"                              # 26 first statement of the repeat
           "    v1_o.lo(j) = 13;\n"                              # 27
           "  until (s1_c >= 2 or s1_d = 1));\n"                 # 28 `until (...))` closes the repeat only
           "  v1_p.up(j) = 14;\n"                                # 29 between the until and the if's `);`
           ");\n"                                                # 30
           "v1_q.fx(j) = 15;\n"                                  # 31 no block again
           "Repeat( v1_r.l(j) = 16;\n"                           # 32 first statement on the repeat's own line
           "until s1_c = 2);\n"                                  # 33 unparenthesized until, as price_aug22
           "v1_s.lo(j) = 17;\n"                                  # 34 no block again
           # bare `repeat ... until cond;` (fix-audit LOW-2)
           "if (s1_u = 1,\n"                                     # 35
           "  repeat\n"                                          # 36 a bare repeat inside an if
           "    if (s1_v = 1,\n"                                 # 37 a block header glued to `repeat`
           "      v1_t.lo(j) = 18;\n"                            # 38 first statement of the bare repeat
           "    );\n"                                            # 39 closes the inner if only
           "    v1_u.up(j) = 19;\n"                              # 40 still in the repeat and the outer if
           "  until s1_c = 3;\n"                                 # 41 `until` ends the bare repeat
           "  v1_v.fx(j) = 20;\n"                                # 42 after `until ...;`, inside the if
           ");\n"                                                # 43
           "v1_w.fx(j) = 21;\n"                                  # 44 no block again
           "repeat ( v1_x.l(j) = 22;\n"                          # 45 `repeat (` with a space is the parenthesized form
           "until s1_c = 4);\n"                                  # 46
           "v1_y.lo(j) = 23;\n"                                  # 47 no block again
           "if (s1_w = 1, repeat v1_z.fx(j) = 24;\n"             # 48 a bare repeat glued to its if header
           "until s1_c = 5);\n"                                  # 49 the until ends the repeat, its `)` the if
           "v1_za.fx(j) = 25;\n")                                # 50 no block again
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "presolve.gms"
        f.write_text(src, encoding="utf-8")
        rows = {b["variable"]: b for b in bounds.parse_bounds(f, Path(td), "presolve")}
    line = {v: int(b["where"].rsplit(":", 1)[1]) for v, b in rows.items()}
    guard = {v: b["guard"] for v, b in rows.items()}
    checks.append(("bounds: the first statement after a block header is captured, at its own line",
                   line.get("v1_b") == 4 and line.get("v1_d") == 7 and line.get("v1_e") == 9 and line.get("v1_f") == 11
                   and line.get("v1_g") == 13 and line.get("v1_j") == 19 and line.get("v1_k") == 21))
    checks.append(("bounds: every bound statement of the block fixture is found (26 of 26; the $if line is not parsed)",
                   sorted(rows) == sorted([f"v1_{c}" for c in "abcdefghijklnopqrstuvwxyz"] + ["v1_za"])))
    checks.append(("bounds: a statement outside any block has no guard, before, between and after blocks",
                   guard.get("v1_a") == "" and guard.get("v1_i") == "" and guard.get("v1_l") == ""))
    checks.append(("bounds: if-branch statements carry the condition, first statement and later ones alike",
                   guard.get("v1_b") == guard.get("v1_c") == "if (s1_x = 1 AND m_year(t) > 2020)"))
    checks.append(("bounds: elseif in both spellings names its own condition and the if it follows",
                   guard.get("v1_d") == "elseif (s1_x = 2), after if (s1_x = 1 AND m_year(t) > 2020)"
                   and guard.get("v1_e") == "elseif (s1_x = 3), after if (s1_x = 1 AND m_year(t) > 2020)"))
    checks.append(("bounds: the else branch is named as such",
                   guard.get("v1_f") == "else of if (s1_x = 1 AND m_year(t) > 2020)"))
    checks.append(("bounds: a nested block adds its condition, and closing it returns to the outer branch",
                   guard.get("v1_g") == "else of if (s1_x = 1 AND m_year(t) > 2020); if (s1_y = 1)"
                   and guard.get("v1_h") == "else of if (s1_x = 1 AND m_year(t) > 2020)"))
    checks.append(("bounds: a loop is a block too", guard.get("v1_j") == "loop(t2)"))
    checks.append(("bounds: a one-line if keeps its guard, its right-hand side whole, and closes",
                   guard.get("v1_k") == "if (s1_z = 1)" and rows["v1_k"]["rhs"] == "max(0, 9)"))
    checks.append(("bounds: the $-condition on the left-hand side stays in its own column",
                   rows["v1_c"]["condition"] == "$(ord(j)=1)" and rows["v1_c"]["rhs"] == "2"))
    checks.append(("bounds: right-hand sides are not cut by block handling",
                   rows["v1_g"]["rhs"] == "sum(i, p(i))" and rows["v1_h"]["rhs"] == "6"))
    # repeat (audit 2026-10-25, MEDIUM-3): `repeat(` is a block with no condition; its first
    # statement arrives glued to it, and the `)` that ends `until ...)` closes the repeat, not the
    # block around it.
    checks.append(("bounds: the first statement of a repeat (glued to `repeat(`) is captured at its own line, "
                   "with the repeat in its guard",
                   line.get("v1_n") == 26 and guard.get("v1_n") == "if (s1_r = 1); repeat"
                   and line.get("v1_r") == 32 and guard.get("v1_r") == "repeat"))
    checks.append(("bounds: a later statement of a repeat inside an if carries both blocks",
                   guard.get("v1_o") == "if (s1_r = 1); repeat"))
    checks.append(("bounds NEAR MISS: a statement between `until ...)` and the enclosing `);` keeps the if, "
                   "and loses the repeat (the `until` parenthesis did not pop the if early)",
                   guard.get("v1_p") == "if (s1_r = 1)" and rows["v1_p"]["rhs"] == "14"))
    checks.append(("bounds NEAR MISS: after a repeat closes (parenthesized or bare `until`), no guard is left",
                   guard.get("v1_q") == "" and guard.get("v1_s") == ""))
    # bare repeat (fix-audit LOW-2): `repeat` with no parenthesis is a block closed by `until ...;`
    checks.append(("bounds: a bound in a block that is the first statement of a bare `repeat` (inside an if) is captured, "
                   "with the if, the repeat and its own block in its guard",
                   line.get("v1_t") == 38 and guard.get("v1_t") == "if (s1_u = 1); repeat; if (s1_v = 1)"))
    checks.append(("bounds: after the block inside a bare repeat closes, a statement keeps the repeat and the outer if",
                   guard.get("v1_u") == "if (s1_u = 1); repeat"))
    # walk_blocks on its own (fix-audit 2026-10-25, MEDIUM-1): an `until` that does not begin a line still ends a
    # bare repeat, in order with the parentheses around it
    from gams_index import bounds as _bounds

    def _guards(src):
        return {t.split("=")[0].strip(): g for _, t, g in _bounds.walk_blocks(src)}
    g_one = _guards(["repeat s1_a = s1_a + 0; until s1_a >= 0;", "v9_a.fx(j) = 6;"])
    g_if = _guards(["if (s1_b < 0,", "  repeat", "    s1_b = s1_b + 0; until s1_b >= 0;", "  v9_b.lo(j) = 7;", ");",
                    "v9_c.up(j) = 8;"])
    g_loop = _guards(["loop(t,", "  repeat", "    if (s1_c < 0,", "      s1_c = 1;", "    ); until s1_c >= 0;",
                      "  v9_d.up(j) = 10;", ");", "v9_e.fx(j) = 11;"])
    checks.append(("bounds: a bare repeat ends at `stmt; until c;` on one line and at `); until c;`, so later guards stay right",
                   g_one.get("v9_a.fx(j)") == "" and g_if.get("v9_b.lo(j)") == "if (s1_b < 0)" and g_if.get("v9_c.up(j)") == ""
                   and g_loop.get("v9_d.up(j)") == "loop(t)" and g_loop.get("v9_e.fx(j)") == ""))
    # runscripts on its own (fix-audit 2026-10-25, MEDIUM-2): a literal set before a loop over the same name is not the
    # variable's value after the loop
    from gams_index import runscripts as _runscripts
    with tempfile.TemporaryDirectory() as _td:
        _r = Path(_td)
        (_r / "scripts").mkdir()
        (_r / "scripts" / "s.R").write_text('tc2 <- "preloop_literal_jan01"\nfor (tc2 in c("a", "b")) { print(tc2) }\n'
                                            'cfg$gms$tc <- tc2\n', encoding="utf-8")
        _tc = [a for a in _runscripts.parse_script(_r / "scripts" / "s.R", _r)["gms_assignments"] if a["key"] == "tc"]
    checks.append(("runscripts NEAR MISS: after a loop, a variable is not resolved to a literal set before the loop",
                   len(_tc) == 1 and "preloop_literal" not in str(_tc[0]["value"])))
    # A15 (fix-audit 2026-10-25, LOW-2): `m_year` of a time set, lagged or not, is a mapping; of a quoted year, a value
    from gams_index import anomalies as _anomalies
    checks.append(("anomalies A15: `m_year(t-1)` and `m_year(t)` are calls of a time set; `m_year(\"y2020\")` is not",
                   all(_anomalies.M_YEAR_CALL_RE.search(x) for x in ("m_year(t-1)", "m_year(t)", "m_year( t2 )"))
                   and not any(_anomalies.M_YEAR_CALL_RE.search(x) for x in ('m_year("y2020")', "m_year('y2020')", 'm_year( "y2020" )',
                                                                   "m_year(\t'y2020')", "pm_year(t)"))))
    # final audit 2026-10-26: inputs that told the surviving mutants apart (LOW-6.3) and the same-line literal (LOW-2)
    checks.append(("anomalies A15: `M_YEAR(t)` and `m_year (t)` are calls of a time set; `m_year()` is not",
                   all(_anomalies.M_YEAR_CALL_RE.search(x) for x in ("M_YEAR(t)", "m_year (t)"))
                   and not _anomalies.M_YEAR_CALL_RE.search("m_year()")))
    g_word = _guards(["repeat", "  untilx = 1;", "  p_until = 2;", "  v9_f.fx(j) = 1;", "until s1_a >= 0;", "v9_g.fx(j) = 2;"])
    g_nest = _guards(["repeat", "  s1_x = 1; repeat( s1_y = 2; until s1_z);", "  v9_h.fx(j) = 3;", "until s1_x >= 0;",
                      "v9_i.fx(j) = 4;"])
    checks.append(("bounds: `untilx`, `p_until` and an `until` inside a nested `repeat(` do not end a bare repeat",
                   g_word.get("v9_f.fx(j)") == "repeat" and g_word.get("v9_g.fx(j)") == ""
                   and g_nest.get("v9_h.fx(j)") == "repeat" and g_nest.get("v9_i.fx(j)") == ""))
    with tempfile.TemporaryDirectory() as _td:
        _r = Path(_td)
        (_r / "scripts").mkdir()
        (_r / "scripts" / "s.R").write_text('tc2 <- "preloop_same_line"; for (tc2 in c("a", "b")) print(tc2)\n'
                                            'cfg$gms$tc <- tc2\ntc3 <- "x"; for (tc4 in c("a")) print(tc4)\n'
                                            'cfg$gms$td <- tc3\n', encoding="utf-8")
        _as = {a["key"]: a for a in _runscripts.parse_script(_r / "scripts" / "s.R", _r)["gms_assignments"]}
    checks.append(("runscripts NEAR MISS: a literal set before a loop over it on the same line does not hold after the "
                   "loop; one over another name does",
                   "preloop_same_line" not in str(_as.get("tc", {}).get("value")) and _as.get("td", {}).get("value") == '"x"'))
    checks.append(("bounds NEAR MISS: a statement after `until ...;` of a bare repeat inside an if keeps the if only; after the if, none",
                   guard.get("v1_v") == "if (s1_u = 1)" and guard.get("v1_w") == ""))
    checks.append(("bounds: `repeat (` with a space is the parenthesized repeat (its first statement captured, closed by `until ...)`)",
                   line.get("v1_x") == 45 and guard.get("v1_x") == "repeat" and guard.get("v1_y") == ""))
    checks.append(("bounds: `if (c, repeat stmt;` / `until x);` - the until ends the bare repeat, the `)` it carries the if",
                   guard.get("v1_z") == "if (s1_w = 1); repeat" and guard.get("v1_za") == ""))



def gams_file_checks() -> list[tuple[str, bool]]:
    """common.GamsFile, the one reader of statements: roles, heads, branches, macros (C05, C06, C11, C12, C44, C45, C47)."""
    from gams_index import common, rolemap
    macros = common.tree_macros({"core/macros.gms": [
        "$macro m_fix(x,arg) x.fx arg$(x.up arg > 0) = x.up arg;",
        "$macro m_sum(x,sets) sum((&&sets), x(&&sets))"]})
    src = ("$setglobal c1_way  up\n"                                    # 1
           "scalar s1_a text, s1_b text (e.g., due to x) / 1 /;\n"            # 2 the commas start new entries
           "$ifthen \"%c1_way%\" == \"down\"\n"                         # 3
           "p1_x(j) = 1;\n"                                             # 4 off by default
           "$elseif \"%c1_way%\" == \"up\" p1_x(j) = s1_a;\n"          # 5 on, the statement behind the condition
           "$else\n"                                                    # 6
           "p1_x(j) = 2;\n"                                             # 7 off
           "$endif\n"                                                   # 8
           "$if exist \"f.gdx\" p1_x(j) = 3;\n"                         # 9 undecided
           "if (s1_a = 1, pm_y(j) = 1;\n"                               # 10
           "elseif s1_a = 2, pm_y(j)$(s1_b = 1)\n"                      # 11
           "   = p1_x(j);\n"                                            # 12
           "else pm_y(j) = 3; );\n"                                     # 13
           "loop(t, m_fix(vm_z,(j)); vm_z.lo(j) = 0; vm_z.scale(j) = 10; );\n"  # 14
           "p1_x(j) = m_sum(p1_w,\"j,k\") + sum(k, p1_w(j,k));\n"        # 15
           "display \"s1_a in a text\", p1_x;\n")                       # 16
    f = common.GamsFile(src.splitlines(), macros)

    def got(name, *roles):
        return [(m.line, m.role, m.attr) for m in f.mentions.get(name, []) if m.role in roles]
    up = {"c1_way": "up"}.get
    guards = {st.line: st.guard for st in f.statements if st.kind == "assignment"}
    checks = [
        ("statement reader: the heads of $if, $elseif, if(, elseif and else are taken off, so what follows is an assignment",
         got("p1_x", "assigned") == [(n, "assigned", "") for n in (4, 5, 7, 9, 15)]
         and got("pm_y", "assigned") == [(n, "assigned", "") for n in (10, 11, 13)]),
        ("statement reader: an `=` inside parentheses assigns nothing, and the names of a condition are read",
         got("s1_a", "assigned", "read") == [(5, "read", ""), (10, "read", ""), (11, "read", "")]
         and got("s1_b", "assigned", "read") == [(11, "read", "")]),
        ("statement reader: the run-time blocks around a statement",
         guards[10] == ("if (s1_a = 1)",) and guards[11] == ("elseif (s1_a = 2), after if (s1_a = 1)",)
         and guards[13] == ("else of if (s1_a = 1)",) and guards[14] == ("loop(t)",)),
        ("statement reader: branches are on, off or undecided under given values, and undecided without a value",
         [f.on(n, up) for n in (4, 5, 7, 9, 10)] == [False, True, False, None, True] and f.on(4, lambda name: None) is None),
        ("statement reader: a macro that assigns its argument, a bound and a scale are three attributes of one symbol",
         got("vm_z", "assigned") == [(14, "assigned", "fx"), (14, "assigned", "lo"), (14, "assigned", "scale")]
         and [m.macro for m in f.mentions["vm_z"]] == ["m_fix", "", ""]),
        ("statement reader: names in a quoted argument that the macro writes with `&&` are uses; other quoted words are text",
         got("k", "read") == [(15, "read", ""), (15, "read", ""), (15, "read", "")] and got("s1_a", "text") == [(16, "text", "")]),
        ("statement reader: a comma in the text of a declaration starts a new entry, inside parentheses too (GAMS 51.3)",
         [(st.name, st.stray, bool(st.lists)) for st in f.statements if st.kind == "declaration"]
         == [("s1_a", "", False), ("s1_b", "s1_a", False), ("due", "s1_b", True)]),
    ]
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _w(root, "core/macros.gms", "$macro m_fix(x,arg) x.fx arg$(x.up arg > 0) = x.up arg;\n")
        _w(root, "modules/12_a/real/declarations.gms", "parameters pm_rate(i) of im_shr (1);\npositive variable vm_zed(j) z (1);\n")
        _w(root, "modules/12_a/real/preloop.gms",
           '$if "%c12_x%" == "a" pm_rate(i) = 1;\n$else pm_rate(i) = 2;\nif (s12_y = 1, im_shr(i) = 1; );\nm_fix(vm_zed,(j));\n')
        _w(root, "modules/13_b/real/preloop.gms", "p13(i) = pm_rate(i) + im_shr(i);\n")
        whole = rolemap.build(root, {})["whole"]
        # what only a default run counts: 13_b/off, a dead phase file, a `$if` that is off, a copy for the report
        _w(root, "modules/13_b/off/preloop.gms", "vm_zed.fx(j) = im_shr(i);\n")
        _w(root, "modules/13_b/real/nl_fix.gms", "pm_rate(i) = 5;\n")
        _w(root, "modules/12_a/real/postsolve.gms", ' ov_zed(t,j,"level") = vm_zed.l(j);\n pm_rate(i) = pm_rate(i) + 1;\n')
        rm = rolemap.build(root, {"12_a": {"active": "real"}, "13_b": {"active": "real"}},
                           {"dead_files": {"modules/13_b/real/nl_fix.gms"}, "switch_index": {"entries": [{"key": "c12_x", "value": '"b"'}]}})
        text = rolemap.render(rm)
        _w(root, "modules/13_b/real/preloop.gms", "p13(i) = pm_rate(i) + im_shr(i);\n$if \"%c13_z%\" == \"a\" p13(i) = vm_zed.l(i);\n")
        by_file = [rolemap.build(root, {}, {"switch_index": {k: [{"name": "c13_z", "form": "setglobal", "value": "b"}]}})["whole"]["vm_zed"]
                   for k in ("no_cfg_key_switches", "no_cfg_key_switches_inactive")]
    checks.append(("role map: a slice that the default run has as well is not listed as only in other code",
                   "module 13 (only in code that a default run leaves out): populates (j)" in text
                   and "module 12 (only in code that a default run leaves out)" not in text))
    many = [["t", f'"k{i}"'] for i in range(12)]
    checks.append(("role map: every slice of a module is printed, however many", all(f'(t,"k{i}")' in rolemap.render(
        {"whole": {"vm_x": {}}, "slices": {"vm_x": {"51": {"READ": many}}}, "stats": {"variables": 1, "sliced": 1}}) for i in range(12))))
    checks.append(("role map: a switch without a key in default.cfg decides a branch by its $setglobal",
                   [(x["read_by"], x["elsewhere"]["read_by"]) for x in by_file] == [([], ["13"])] * 2))
    checks.append(("role map: a default run apart from other code; a copy for the report reads nothing; a symbol on both sides is filled and read",
                   {k: (v["populated_by"], v["read_by"], v["elsewhere"]["populated_by"], v["elsewhere"]["read_by"]) for k, v in rm["whole"].items()}
                   == {"pm_rate": (["12"], ["12", "13"], ["13"], []), "im_shr": (["12"], ["13"], [], []), "vm_zed": (["12"], [], ["13"], [])}
                   and "only in code that a default run leaves out: populated by: 13" in text))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _w(root, "modules/12_a/module.gms", '$Ifi "%rate%" == "r1" $include "./modules/12_a/r1/realization.gms"\n')
        _w(root, "config/default.cfg", "# * (r1): the default\ncfg$gms$rate <- \"r1\"   # def = r1\ncfg$gms$c12_x <- \"a\"\ncfg$gms$c12_y <- \"a\"\n"
                                       "# * options: a, b\n\ncfg$gms$rate <- 'r2'\n")
        act = common.active_realizations(root)["12_a"]["active"]
        said = {k["key"]: (k["comment_before"], k["comment_after"]) for k in switches.parse_default_cfg(root / "config/default.cfg")[0] if k["line"] < 6}
    checks.append(("config/default.cfg: single quotes are read, and a later line wins, as in R", act == "r2"))
    checks.append(("config/default.cfg: two switches below a module's selector get the comment below them and not the selector's",
                   said == {"rate": (["* (r1): the default"], []), "c12_x": ([], ["* options: a, b"]), "c12_y": ([], ["* options: a, b"])}))
    checks.append(("role map: an assignment behind `$if`, `$else` or `if(` fills, a macro that fixes its argument fills, and a "
                   "declaration reads nothing (C44, C45: pm_interest and three others counted as filled by nobody)",
                   {k: (v["populated_by"], v["read_by"]) for k, v in whole.items()}
                   == {"pm_rate": (["12"], ["13"]), "im_shr": (["12"], ["13"]), "vm_zed": (["12"], [])}))
    return checks


def dollar_condition_checks(checks: list) -> None:
    """A line that starts (after indentation) with a dollar condition, `$(cond)`, continues its statement; only
    `$` followed by a control word is a dollar-control line. Before 2026-11-04 every `$` line was taken for
    control, which cut seven statements of the tree in two (43_water's v43_watavail.fx("ground",j) lost the
    condition on its right-hand side in the bounds index). A `*` after indentation is multiplication, not a
    comment."""
    from gams_index import bounds, common, realizations
    src = ("p1_a(j) =\n"                                        # 1  an assignment ...
           "    (p1_b(j) / p1_c(j))\n"                          # 2
           "    $(p1_c(j) > 1e-4)\n"                            # 3  ... continued by a `$(` condition
           "    * p1_d(j);\n"                                   # 4  ... and by an indented `*` (multiplication)
           "v1_e.fx(j) = v1_e.up(j)\n"                          # 5  a bound ...
           "    + p1_f(j)\n"                                    # 6
           "    $(p1_f(j) > 0);\n"                              # 7  ... whose right-hand side ends in a condition
           "$ifi \"%c1_x%\" == \"on\" $include \"./a.gms\"\n"     # 8  control lines stay statements of their own
           "$IFTHEN.t %c1_y% == 1\n"                            # 9  (any case, a tagged form)
           "$endif.t\n"                                         # 10
           "q1_g(j)\n"                                          # 11 an equation definition ...
           " $(p1_c(j) < 1) ..\n"                               # 12 ... with its condition on a line of its own
           "    v1_e(j) =g= p1_b(j);\n")                        # 13
    lines = src.splitlines()
    st = dict(common.statements(lines))
    checks.append(("statements: a `$(` line continues an assignment, a bound and an equation definition; an "
                   "indented `*` line continues its statement",
                   sorted(st) == [1, 5, 8, 9, 10, 11]
                   and st[1].endswith("$(p1_c(j) > 1e-4) * p1_d(j);")
                   and st[5].endswith("$(p1_f(j) > 0);")
                   and st[11] == "q1_g(j) $(p1_c(j) < 1) .. v1_e(j) =g= p1_b(j);"))
    checks += gams_file_checks()
    checks.append(("is_dollar_control: $ifi, $IFTHEN.t and $endif.t are control lines; `$(`, `$sameas(` and `$ (` "
                   "are dollar conditions",
                   [common.is_dollar_control(x) for x in
                    (lines[7], lines[8], lines[9], lines[2], "  $sameas(j, 'a')", "$ (x > 1)")]
                   == [True, True, True, False, False, False]))
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "presolve.gms"
        f.write_text(src, encoding="utf-8")
        rows = {b["variable"]: b for b in bounds.parse_bounds(f, Path(td), "presolve")}
        kind = realizations.phase_kind([f])
        g = Path(td) / "equations.gms"
        g.write_text("equations q1_g(j) x;\n" + "\n".join(lines[10:13]) + "\n", encoding="utf-8")
        eq_kind = realizations.phase_kind([g])
    b = rows.get("v1_e", {})
    checks.append(("bounds: a `$(` condition on its own line stays in the bound's right-hand side, at the "
                   "statement's first line",
                   b.get("rhs") == "v1_e.up(j) + p1_f(j) $(p1_f(j) > 0)" and b.get("where", "").endswith(":5")))
    checks.append(("phase_kind: an equation definition whose `$(` condition sits on a line of its own is a "
                   "definition; the file with assignments is executable",
                   eq_kind == "definitions" and kind == "executable"))


def phase_label_checks(checks: list) -> None:
    """The phase labels of the realization index on a tree of two modules, each case a mutant of the
    labelling that the main fixture let through: every active file decides (not the first only), only a
    phase before the time loop is relabelled, a phase with no active file keeps its label, and equation
    definitions with declarations are generated at each solve, not executed once."""
    from gams_index import common, realizations
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        _w(root, "main.gms", "".join(f'$batinclude "./modules/include.gms" {ph}\n'
                                     for ph in ("sets", "declarations", "equations", "start", "preloop"))
           + 'loop (t,\n$batinclude "./modules/include.gms" presolve\n);\n')
        _w(root, "config/default.cfg", 'cfg$gms$aa <- "r1"\ncfg$gms$bb <- "r1"\n')
        files = {"10_aa": {"sets": "sets i / i1 /;\n",                                  # declarations ...
                           "declarations": "parameters p(i) x;\nmodel m / all /;\n",   # ... model included
                           "equations": "q10_a(i) .. p(i) =e= 1;\n",
                           "preloop": "q10_b(i) .. p(i) =l= 2;\np(i) = 2;\n",          # a definition and an assignment
                           "presolve": "* comments only, in the time loop\n"},
                  "20_bb": {"sets": "sets k / k1 /;\nk(k) = yes;\n",                   # the second file executes
                            "declarations": "scalars s / 1 /;\n",
                            # a `$(` condition on a line of its own continues the statement (21_trade's q21_excess_dem)
                            "equations": "equations q20_b x;\nq20_b$(s >= 1) .. s =g= 0;\n"
                                         "q20_c(k) ..\n  s =g= sum(k, 1)\n  $(s < 1);\n"}}
        for mod, phases in files.items():
            key = mod.split("_", 1)[1]
            _w(root, f"modules/{mod}/module.gms", f'$Ifi "%{key}%" == "r1" $include "./modules/{mod}/r1/realization.gms"\n')
            _w(root, f"modules/{mod}/r1/realization.gms",
               "".join(f'$Ifi "%phase%" == "{ph}" $include "./modules/{mod}/r1/{ph}.gms"\n' for ph in phases))
            for ph, text in phases.items():
                _w(root, f"modules/{mod}/r1/{ph}.gms", text)
        stages = {p["phase"]: p["stage"] for p in realizations.build(root, common.active_realizations(root))["phase_sequence"]}
    checks += [
        ("phase labels: a phase whose first active file holds declarations only but whose second executes is "
         "executed once", stages.get("sets") == "before the time loop (once)"),
        ("phase labels: declarations and a model statement in every active file -> compiled, not executed",
         stages.get("declarations") == "before the time loop (compiled, not executed)"),
        ("phase labels: equation definitions (one with a `>=` in its condition, one with a `$(` condition on a line "
         "of its own) and declarations -> compiled; generated at each solve",
         stages.get("equations") == "compiled; generated at each solve"),
        ("phase labels: a definition beside an assignment -> executed once", stages.get("preloop") == "before the time loop (once)"),
        ("phase labels: a phase no active realization has keeps its label", stages.get("start") == "before the time loop (once)"),
        ("phase labels: a phase in the time loop is never relabelled, though its file holds no statement",
         stages.get("presolve") == "in the time loop (each time step)"),
    ]
    # `!!` is code, not a comment, in MAgPIE (no $onEolCom): a `)` after it closes the block
    blocks = realizations.enclosing_blocks(["loop (t,", "x = 1; !! )", "y = 2;"])
    checks.append(("enclosing_blocks: `!!` is not an end-of-line comment (MAgPIE sets no $onEolCom)",
                   blocks == [[], ["loop (t"], []]))


def build_driver_checks(checks: list) -> None:
    """The build driver itself (build.py): the git stamp, the JSON it writes, the output folder, the given
    commit, the on-demand defaults and the command line's on-demand and drop paths. Added to kill mutation
    survivors in build.py. One survivor is equivalent and has no check: in main(), the unlink of
    MANIFEST.json before `BUILD REJECTED` passes `missing_ok=True`, but that branch runs only after a full
    build (no --products), which always writes the manifest, so the file is there either way."""
    import contextlib
    import io
    import os
    import subprocess
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        root = t / "m"
        write_fixture(root)
        g = t / "g"
        g.mkdir()
        (g / "f.txt").write_text("x\n")
        try:
            for args in (["init", "-q"], ["add", "f.txt"],
                         ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x"]):
                subprocess.run(["git", "-C", str(g), *args], check=True, capture_output=True, env=env)
            head = subprocess.run(["git", "-C", str(g), "rev-parse", "HEAD"], check=True, capture_output=True,
                                  text=True, env=env).stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            head = f"fixture failed: {e}"
        bad = t / "badgit"
        bad.mkdir()
        (bad / ".git").write_text("not a git dir\n")
        checks.append(("build driver: magpie_sha reads a git tree's commit as text; a tree without .git, or with one git "
                       "cannot read, has none",
                       builder.magpie_sha(g) == head and builder.magpie_sha(root) is None and builder.magpie_sha(bad) is None))
        out = t / "a" / "b" / "idx"
        builder.build(root, out, sha="given1")
        builder.build(root, out, sha="given1")          # into the folder that now exists
        man_txt = (out / "MANIFEST.json").read_text(encoding="utf-8")
        prod_txt = (out / "switch_index.json").read_text(encoding="utf-8")
        checks.append(("build driver: builds into a nested new folder, and again into it; the given commit stamps the build",
                       json.loads(man_txt)["magpie_sha"] == "given1" and json.loads(prod_txt)["magpie_sha"] == "given1"))
        checks.append(("build driver: MANIFEST.json and the product JSON are written with sorted keys",
                       man_txt == json.dumps(json.loads(man_txt), indent=1, sort_keys=True) + "\n"
                       and prod_txt == json.dumps(json.loads(prod_txt), indent=1, sort_keys=True, default=str) + "\n"))
        checks.append(("build driver: the input headers digest does not depend on key order",
                       builder.input_block({"modules": {"b": 1, "a": 2}})["headers_digest"]
                       == builder.input_block({"modules": {"a": 2, "b": 1}})["headers_digest"]))
        _, ctx, active, _ = builder.build_ctx(root, t / "idx_ctx", sha="s")
        checks.append(("build driver: build_ondemand with its defaults builds nothing",
                       builder.build_ondemand(root, t / "idx_ctx", ctx, active, "s") == {}
                       and not (t / "idx_ctx" / "input_columns.json").exists()))

        def run_main(argv, patch=None):
            old_argv, saved = sys.argv, {}
            sys.argv = ["build.py", *argv]
            try:
                for k, v in (patch or {}).items():
                    saved[k] = getattr(builder, k)
                    setattr(builder, k, v)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    return builder.main()
            finally:
                sys.argv = old_argv
                for k, v in saved.items():
                    setattr(builder, k, v)
        o1 = t / "cli1"
        rc1 = run_main(["--gams-root", str(root), "--out", str(o1), "--expect", "none", "--sha", "s", "--input-columns"])
        files1 = json.loads((o1 / "MANIFEST.json").read_text(encoding="utf-8")).get("files", {}) if (o1 / "MANIFEST.json").is_file() else {}
        checks.append(("build driver CLI: --input-columns alone builds input_columns, and the manifest is rewritten to cover it",
                       rc1 == 0 and "input_columns.json" in files1))
        no_floor = {"structure_violations": lambda root: [], "expectation_violations": lambda stats: []}
        o2 = t / "cli2"
        args2 = ["--gams-root", str(root), "--out", str(o2), "--sha", "s"]
        rc_a = run_main(args2, no_floor)
        man = json.loads((o2 / "MANIFEST.json").read_text(encoding="utf-8"))
        inflated = 0
        for prod, floors in builder.FULL_TREE_FLOORS.items():
            for key in floors:
                v = man["stats"].get(prod, {}).get(key)
                if isinstance(v, (int, float)) and v > 0:
                    man["stats"][prod][key] = v * 10
                    inflated += 1
        (o2 / "MANIFEST.json").write_text(json.dumps(man), encoding="utf-8")
        rc_drop = run_main(args2, no_floor)
        gone = not (o2 / "MANIFEST.json").exists()
        builder.build(root, o2, sha="s")
        man = json.loads((o2 / "MANIFEST.json").read_text(encoding="utf-8"))
        for prod, floors in builder.FULL_TREE_FLOORS.items():
            for key in floors:
                v = man["stats"].get(prod, {}).get(key)
                if isinstance(v, (int, float)) and v > 0:
                    man["stats"][prod][key] = v * 10
        (o2 / "MANIFEST.json").write_text(json.dumps(man), encoding="utf-8")
        rc_accept = run_main(args2 + ["--accept-drop"], no_floor)
        checks.append(("build driver CLI: a count that fell since the previous build rejects it (exit 3, manifest removed); "
                       "--accept-drop accepts it",
                       rc_a == 0 and inflated > 0 and rc_drop == 3 and gone and rc_accept == 0))


def main() -> int:
    """Portable checks: fixtures only. They must pass on any machine and beside any MAgPIE tree."""
    checks: list = []
    fixture_checks(checks)
    regression_checks(checks)
    bounds_block_checks(checks)
    dollar_condition_checks(checks)
    phase_label_checks(checks)
    build_driver_checks(checks)
    return _report(checks, "portable")


def main_pinned(root: Path | None = None) -> int:
    """Pinned checks: facts of one MAgPIE commit. Exit 4 (not run, which is not a pass) on any other tree."""
    root = root or builder.GAMS_DEFAULT
    if not (root / "config" / "default.cfg").is_file():
        print(f"selftest: NOT RUN (pinned) - no MAgPIE checkout at the given root")
        return 4
    sha = builder.magpie_sha(root)
    if sha != PIN_SHA:
        print(f"selftest: NOT RUN (pinned) - these checks describe MAgPIE {PIN_SHA[:9]}; this tree is at "
              f"{sha[:9] if sha else 'an unknown commit'}. Run them on a checkout or archive of the pinned commit.")
        return 4
    checks: list = []
    real_tree_checks(checks, root)
    from gams_index import common
    dirty = common.tree_state(root).get("dirty_files")
    if dirty:
        print(f"selftest: NOTE - the tree has {dirty} uncommitted file(s); the pin names the commit, "
              f"so these checks ran on a tree that the commit hash does not fully identify")
    return _report(checks, "pinned at " + PIN_SHA[:9])


if __name__ == "__main__":
    sys.exit(main())
