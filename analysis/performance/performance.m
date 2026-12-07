%PERFORMANCE Rev B performance, propulsion, hand launch, mission and V-n (MATLAB hand calculations).
%   Run: run_matlab_file analysis/performance/performance.m   (after analysis/aero/avl_stability.py and
%   drag_buildup.m). Reads aircraft/key_numbers.json (masses, CLmax, wing), analysis/aero/stability.json (AVL trim
%   sweeps: CD with the wing / tail profile drag, alpha(CL)), drag_buildup.json (parasite drag of pod, booms ...),
%   the UIUC propeller data in data/uiuc_apce_*/ and analysis/aero/airfoil/airfoil_metrics.csv (XFOIL).
%   Propulsion is calibrated to DYS's measured static points (D2830-1000KV, 3S, 100 % throttle; see
%   abstract/research/COMPONENTS_ROBU.md): 10x5 953 g / 16.8 A / 8199 rpm at 11.70 V; APC 9x6 820 g / 13.72 A /
%   8765 rpm at 11.76 V. Writes results.json and fig/*.png|pdf. Never calls restoredefaultpath.
clearvars; close all;
here = fileparts(mfilename('fullpath'));
repo = fileparts(fileparts(here));
addpath(fullfile(repo, 'abstract', 'style'));
S = figstyle();
figdir = fullfile(here, 'fig');
if ~exist(figdir, 'dir'), mkdir(figdir); end
K = jsondecode(fileread(fullfile(repo, 'aircraft', 'key_numbers.json')));
A = jsondecode(fileread(fullfile(repo, 'analysis', 'aero', 'stability.json')));
DB = jsondecode(fileread(fullfile(here, 'drag_buildup.json')));
g = 9.81;
Sw = K.dimensions.wing_area_m2; b = K.dimensions.span_mm / 1e3; c = K.dimensions.chord_mm / 1e3;
AR = b^2 / Sw;
m.loaded = K.mass.loaded_g / 1e3; m.empty = K.mass.empty_g / 1e3;
CLmax = K.aero.CLmax_trimmed;
RHO = [1.05 1.15]; RHOLAB = {'Bengaluru 1.05', 'Chennai 1.15'};
cases = {'loaded', 'empty'};
VCRUISE = struct('loaded', 14.0, 'empty', 11.0);   % abstract: 14 m/s loaded (~ best L/D, CFD speed), 10-11 m/s after
R = struct();

%% 1. Drag polar: AVL (induced + wing / tail profile, trimmed) + parasite build-up, fitted CD = CD0 + K CL^2
dCD0 = DB.dCD0_parasite;
for k = 1:2
    sw = A.cases.(cases{k}).trim_sweep;
    CL = [sw.CL]'; CD = [sw.CD_avl]' + dCD0;
    use = CL >= 0.2 & CL <= 1.25;
    p = polyfit(CL(use).^2, CD(use), 1);
    fit = p(2) + p(1) * CL.^2;
    ss = sum((CD(use) - mean(CD(use))).^2);
    pol.(cases{k}) = struct('CD0', p(2), 'K', p(1), 'e', 1 / (pi * AR * p(1)), ...
        'R2', 1 - sum((CD(use) - fit(use)).^2) / ss, 'max_err_pct', 100 * max(abs(fit(use) - CD(use)) ./ CD(use)), ...
        'CL', CL, 'CD', CD, 'alpha', [sw.alpha]');
end
R.polar = rmfield(pol.loaded, {'CL', 'CD', 'alpha'});
R.polar_empty = rmfield(pol.empty, {'CL', 'CD', 'alpha'});
R.polar.dCD0_parasite = dCD0;
fprintf('Polar (loaded CG): CD0 %.4f  K %.4f  e %.3f\n', pol.loaded.CD0, pol.loaded.K, pol.loaded.e);

%% 2. Propulsion: calibration to the DYS static measurements
meas = struct('prop', {'10x5', '9x6'}, 'D_in', {10, 9}, 'V', {11.70, 11.76}, 'I', {16.80, 13.72}, ...
    'rpm', {8199, 8765}, 'T_g', {953, 820}, 'P_W', {196.6, 161.3});
rho_bench = 1.18;                                   % DYS sheet at 26 degC, sea level (est. pressure 1013 hPa)
Mx = [[meas.rpm]', [meas.I]'];                      % rpm / Kv_eff + I R = V  (two points, exact)
sol = Mx \ [meas.V]';
P.Kv_eff = 1 / sol(1); P.R = sol(2);                % effective Kv and R (motor + ESC + leads)
P.Kvr = P.Kv_eff * 2 * pi / 60; P.Kt = 1 / P.Kvr;
P.I0 = 0.86;                                        % DYS D2830 EVO listing (no-load current)
P.Rpack = 0.045;                                    % new 3S 1000 mAh 30C pack, 15 mOhm per cell (est.)
P.Vfresh = 12.6; P.Vmid = 11.1;                     % 4.2 V / cell freshly charged; 3.7 V / cell mid-discharge
P.I_avionics = 0.5;                                 % receiver + 5 MG90S servos, average (est.)
for i = 1:2
    n = meas(i).rpm / 60; D = meas(i).D_in * 0.0254;
    Psh = (meas(i).V - meas(i).I * P.R) * (meas(i).I - P.I0);
    meas(i).CT = meas(i).T_g * 1e-3 * g / (rho_bench * n^2 * D^4);
    meas(i).CP = Psh / (rho_bench * n^3 * D^5);
    meas(i).P_shaft_W = Psh; meas(i).eta_motor = Psh / (meas(i).V * meas(i).I);
end
% propellers: UIUC APC thin-electric J-curves scaled to the calibrated static CT, CP
dd = fullfile(here, 'data');
pr.p10x5 = uiucprop(fullfile(dd, 'uiuc_apce_10x5'), 'apce_10x5_static_pg0819.txt', ...
    {'apce_10x5_kt0825_6707.txt', 'apce_10x5_kt0826_6710.txt'}, 10, meas(1).CT, meas(1).CP, '10x5');
pr.p9x6 = uiucprop(fullfile(dd, 'uiuc_apce_9x6'), 'apce_9x6_static_rd0987.txt', ...
    {'apce_9x6_rd0993_6701.txt', 'apce_9x6_rd0994_6715.txt'}, 9, meas(2).CT, meas(2).CP, '9x6');
s45 = readmatrix(fullfile(dd, 'uiuc_apce_9x4.5', 'apce_9x4.5_static_rd0995.txt'), 'NumHeaderLines', 1);
fr = (5 - 4.5) / (6 - 4.5);                         % 9x5: between APC 9x4.5 and 9x6 by pitch, x the 9x6 calibration
CT95 = (s45(end, 2) + fr * (pr.p9x6.CTu0 - s45(end, 2))) * pr.p9x6.kCT;
CP95 = (s45(end, 3) + fr * (pr.p9x6.CPu0 - s45(end, 3))) * pr.p9x6.kCP;
pr.p9x5 = struct('name', '9x5', 'D', 9 * 0.0254, 'J', [0; 1], 'CT', [CT95; CT95], 'CP', [CP95; CP95], ...
    'kCT', pr.p9x6.kCT, 'kCP', pr.p9x6.kCP, 'CTu0', NaN, 'CPu0', NaN);
R.calibration = struct('Kv_eff_rpm_per_V', P.Kv_eff, 'R_total_ohm', P.R, 'I0_A', P.I0, 'rho_bench', rho_bench, ...
    'Rpack_ohm', P.Rpack, 'V_fresh_ocv', P.Vfresh, 'V_mid_ocv', P.Vmid, 'measured', meas, ...
    'CT_10x5', meas(1).CT, 'CP_10x5', meas(1).CP, 'CT_9x6', meas(2).CT, 'CP_9x6', meas(2).CP, ...
    'CT_9x5_est', CT95, 'CP_9x5_est', CP95, 'uiuc_static_10x5', [pr.p10x5.CTu0 pr.p10x5.CPu0], ...
    'uiuc_static_9x6', [pr.p9x6.CTu0 pr.p9x6.CPu0]);
fprintf('Calibration: Kv_eff %.0f rpm/V, R %.3f ohm, I0 %.2f A; CT/CP 10x5 %.4f/%.4f (UIUC APC %.4f/%.4f), 9x6 %.4f/%.4f (UIUC %.4f/%.4f)\n', ...
    P.Kv_eff, P.R, P.I0, meas(1).CT, meas(1).CP, pr.p10x5.CTu0, pr.p10x5.CPu0, meas(2).CT, meas(2).CP, pr.p9x6.CTu0, pr.p9x6.CPu0);
% check: the model reproduces the two measured points
for i = 1:2
    o = opoint(P, pr.(['p' meas(i).prop]), 0, rho_bench, 1, meas(i).V, 0);
    R.calibration.check(i) = struct('prop', meas(i).prop, 'T_g', 1e3 * o.T / g, 'I_A', o.Ib, 'rpm', 60 * o.n, ...
        'T_meas', meas(i).T_g, 'I_meas', meas(i).I, 'rpm_meas', meas(i).rpm);
    fprintf('  check %s: %.0f g (%.0f), %.2f A (%.2f), %.0f rpm (%.0f)\n', meas(i).prop, 1e3 * o.T / g, meas(i).T_g, ...
        o.Ib, meas(i).I, 60 * o.n, meas(i).rpm);
end

%% 3. Static thrust and T/W without payload (empty mass from key_numbers.json)
props3 = {'p10x5', 'p9x6', 'p9x5'};
conds = struct('tag', {'bench', 'venue_117', 'venue_fresh', 'bengaluru_fresh', 'bengaluru_117'}, ...
    'rho', {rho_bench, 1.15, 1.15, 1.05, 1.05}, 'Voc', {11.7, 11.7, P.Vfresh, P.Vfresh, 11.7}, ...
    'Rp', {0, 0, P.Rpack, P.Rpack, 0});
TWt = struct([]);
for i = 1:3
    row = struct('prop', pr.(props3{i}).name);
    for j = 1:numel(conds)
        o = opoint(P, pr.(props3{i}), 0, conds(j).rho, 1, conds(j).Voc, conds(j).Rp);
        row.([conds(j).tag '_g']) = 1e3 * o.T / g;
        row.([conds(j).tag '_A']) = o.Ib;
        row.([conds(j).tag '_W']) = o.Pb;
        row.([conds(j).tag '_Vbus']) = o.Vbus;
        row.([conds(j).tag '_TW']) = o.T / (m.empty * g);
    end
    TWt = [TWt, row]; %#ok<AGROW>
    fprintf('%s: bench %.0f g; venue 11.7 V %.0f g T/W %.2f; venue fresh %.0f g T/W %.2f (%.1f A, %.2f V); Bengaluru fresh T/W %.2f\n', ...
        row.prop, row.bench_g, row.venue_117_g, row.venue_117_TW, row.venue_fresh_g, row.venue_fresh_TW, ...
        row.venue_fresh_A, row.venue_fresh_Vbus, row.bengaluru_fresh_TW);
end
R.TW_table = TWt;
R.TW = struct('rule_max', 1.5, 'R3_bengaluru_max', 1.37, 'empty_mass_kg', m.empty, ...
    'venue_fresh_10x5', TWt(1).venue_fresh_TW, 'venue_117_10x5', TWt(1).venue_117_TW, ...
    'bengaluru_fresh_10x5', TWt(1).bengaluru_fresh_TW, 'pass_rule_10x5', TWt(1).venue_fresh_TW <= 1.5, ...
    'pass_R3_10x5', TWt(1).bengaluru_fresh_TW <= 1.37, 'empty_mass_limit_10x5_g', 1e3 * TWt(1).venue_fresh_g / 1e3 / 1.5, ...
    'empty_mass_limit_9x6_g', TWt(2).venue_fresh_g / 1.5);

%% 4. Per propeller (10x5, 9x6): speeds, climb, cruise, turns, launch, mission (mid-pack 11.1 V OCV)
V = (4:0.1:26)';
sw = A.cases.loaded.trim_sweep;
aCL = [[sw.CL]' [sw.alpha]'];
L = struct('h0', 1.8, 'gamma0_deg', 0, 'clearance_m', 0.3, 'CL_frac', 0.9);
PN = {'p10x5', 'p9x6'};
for ip = 1:2
    prop = pr.(PN{ip});
    Tf = zeros(numel(V), 2); If = Tf;
    for k = 1:2
        for i = 1:numel(V)
            o = opoint(P, prop, V(i), RHO(k), 1, P.Vmid, P.Rpack);
            Tf(i, k) = o.T; If(i, k) = o.Ib;
        end
    end
    perf = struct(); curves = struct();
    for ci = 1:2
        cs = cases{ci}; W = m.(cs) * g; pl = pol.(cs);
        for k = 1:2
            rho = RHO(k);
            CLv = 2 * W ./ (rho * V.^2 * Sw);
            Dv = 0.5 * rho * V.^2 * Sw .* (pl.CD0 + pl.K * CLv.^2);
            ok = CLv <= CLmax;
            Vs = sqrt(2 * W / (rho * Sw * CLmax));
            exc = Tf(:, k) - Dv;
            roc = exc .* V / W; gam = asind(min(1, exc / W));
            a1 = ok & V >= 1.1 * Vs; [rocmax, i1] = max(roc .* a1 - 99 * ~a1);
            a2 = ok & V >= 1.2 * Vs; [gmax, i2] = max(gam .* a2 - 99 * ~a2);
            iv = find(exc > 0 & ok, 1, 'last');
            CLmp = sqrt(3 * pl.CD0 / pl.K); CLmd = sqrt(pl.CD0 / pl.K);
            Vmp = sqrt(2 * W / (rho * Sw * min(CLmp, CLmax))); Vmd = sqrt(2 * W / (rho * Sw * CLmd));
            sink = 0.5 * rho * Vmp^3 * Sw * (pl.CD0 + pl.K * min(CLmp, CLmax)^2) / W;
            tag = sprintf('%s_rho%03d', cs, round(100 * rho));
            perf.(tag) = struct('mass_kg', m.(cs), 'rho', rho, 'Vs', Vs, 'V_max_level', V(iv), 'ROC_max', rocmax, ...
                'V_ROC_max', V(i1), 'climb_angle_max_deg', gmax, 'V_climb_angle_max', V(i2), 'V_min_power', Vmp, ...
                'CL_min_power', CLmp, 'min_sink_mps', sink, 'V_best_LD', Vmd, 'CL_best_LD', CLmd, ...
                'LD_max', 1 / (2 * sqrt(pl.CD0 * pl.K)), 'P_req_min_W', min(Dv(ok) .* V(ok)));
            curves.(tag) = struct('V', V, 'D', Dv, 'Preq', Dv .* V, 'roc', roc, 'ok', ok, 'T', Tf(:, k), ...
                'Pav', Tf(:, k) .* V, 'I', If(:, k));
        end
    end
    % cruise (venue) at the abstract speeds
    cr = struct();
    for ci = 1:2
        cs = cases{ci}; W = m.(cs) * g; pl = pol.(cs); pv = perf.(sprintf('%s_rho115', cs));
        pb = perf.(sprintf('%s_rho105', cs)); Vc = VCRUISE.(cs);
        o = cruise(P, prop, pl, W, Sw, 1.15, Vc, P.Vmid, P.Rpack);
        cr.(cs) = struct('V_rec', Vc, 'V_best_LD', pv.V_best_LD, 'V_gust_rule', ceil(2 * (1.2 * pv.Vs + 4)) / 2, ...
            'Vs', pv.Vs, 'V_over_Vs', Vc / pv.Vs, 'V_over_Vs_bengaluru', Vc / pb.Vs, ...
            'V_minus_gust_over_Vs', (Vc - 4) / pv.Vs, 'CL', o.CL, 'LD', o.CL / o.CD, 'drag_N', o.T, ...
            'P_air_W', o.T * Vc, 'throttle', o.d, 'I_batt_A', o.Ib, 'P_batt_W', o.Pb, 'eta_total', o.T * Vc / o.Pb, ...
            'rpm', 60 * o.n, 'endurance_min_80pct', 60 * 0.8 / (o.Ib + P.I_avionics));
    end
    % turns
    tu = struct();
    for ci = 1:2
        cs = cases{ci}; W = m.(cs) * g; pl = pol.(cs); Vc = VCRUISE.(cs); Vs = perf.(sprintf('%s_rho115', cs)).Vs;
        Tav = interp1(V, Tf(:, 2), Vc);
        for phi = [30 45]
            n = 1 / cosd(phi); CLt = n * 2 * W / (1.15 * Vc^2 * Sw);
            Dt = 0.5 * 1.15 * Vc^2 * Sw * (pl.CD0 + pl.K * CLt^2);
            o = cruise(P, prop, pl, W * n, Sw, 1.15, Vc, P.Vmid, P.Rpack);
            tu.(sprintf('%s_bank%d', cs, phi)) = struct('bank_deg', phi, 'n', n, 'V', Vc, ...
                'radius_m', Vc^2 / (g * tand(phi)), 'Vs_turn', Vs * sqrt(n), 'CL', CLt, 'CL_margin', CLmax / CLt, ...
                'drag_N', Dt, 'thrust_avail_N', Tav, 'throttle', o.d, 'I_batt_A', o.Ib, ...
                'level_possible', Tav >= Dt && CLt < CLmax);
        end
    end
    % hand launch
    la = struct(); sims = struct();
    for k = 1:2
        rho = RHO(k); W = m.loaded * g; Vs = sqrt(2 * W / (rho * Sw * CLmax));
        Vy = perf.(sprintf('loaded_rho%03d', round(100 * rho))).V_ROC_max;
        o0 = opoint(P, prop, 0, rho, 1, P.Vmid, P.Rpack);
        Tk = Tf(:, k);
        par = struct('m', m.loaded, 'rho', rho, 'S', Sw, 'CD0', pol.loaded.CD0, 'K', pol.loaded.K, 'CLmax', CLmax, ...
            'CLcap', L.CL_frac * CLmax, 'Vsafe', 1.2 * Vs, 'Vy', Vy, 'W', W, 'aCL', aCL, ...
            'T', @(v) (v < V(1)) * o0.T + (v >= V(1)) * interp1(V, Tk, min(max(v, V(1)), V(end))));
        for V0 = 6:10
            s = launchsim(par, V0, L);
            la.(sprintf('rho%03d_V0_%02d', round(100 * rho), V0)) = struct('V0', V0, 'rho', rho, 'h_min', s.hmin, ...
                'height_loss', L.h0 - s.hmin, 'ground_contact', s.hit, 't_safe_speed', s.tsafe, 'x_at_safe', s.xsafe);
            sims.(sprintf('r%d_v%d', k, V0)) = s;
        end
        la.(sprintf('min_throw_rho%03d', round(100 * rho))) = minthrow(par, L);
        la.(sprintf('Vsafe_rho%03d', round(100 * rho))) = 1.2 * Vs;
    end
    la.assumptions = L;
    % mission (venue)
    s9 = sims.r2_v9; Vy = perf.loaded_rho115.V_ROC_max; rocy = perf.loaded_rho115.ROC_max; hc = 20;
    t1 = s9.tsafe; h1 = interp1(s9.t, s9.h, t1);
    ph = {sprintf('hand launch to 1.2 Vs (9 m/s throw)'), t1, 1.8, h1, interp1(V, If(:, 2), 9), mean(s9.V(s9.t <= t1)) * t1};
    t2 = (hc - h1) / rocy;
    ph(end + 1, :) = {sprintf('climb to %d m at %.1f m/s, full throttle', hc, Vy), t2, h1, hc, interp1(V, If(:, 2), Vy), Vy * t2};
    tl = 45; t3 = tl - t1 - t2;
    ph(end + 1, :) = {sprintf('loaded circuit at %.1f m/s (half in 30 deg turns)', VCRUISE.loaded), t3, hc, hc, ...
        0.5 * (cr.loaded.I_batt_A + tu.loaded_bank30.I_batt_A), VCRUISE.loaded * t3};
    td = 11.5; mm = linspace(m.loaded, m.empty, 24); Id = zeros(size(mm));
    for i = 1:numel(mm)
        o = cruise(P, prop, pol.loaded, mm(i) * g, Sw, 1.15, VCRUISE.loaded, P.Vmid, P.Rpack); Id(i) = o.Ib;
    end
    ph(end + 1, :) = {'release run over the zone, drain 11.5 s', td, hc, hc, mean(Id), VCRUISE.loaded * td};
    t5 = 40;
    ph(end + 1, :) = {sprintf('empty circuit at %.1f m/s (half in 30 deg turns)', VCRUISE.empty), t5, hc, hc, ...
        0.5 * (cr.empty.I_batt_A + tu.empty_bank30.I_batt_A), VCRUISE.empty * t5};
    Vapp = 1.3 * perf.empty_rho115.Vs; CLa_ = 2 * m.empty * g / (1.15 * Vapp^2 * Sw);
    sinkapp = Vapp * (pol.empty.CD0 + pol.empty.K * CLa_^2) / CLa_;
    t6 = hc / sinkapp + 5;
    ph(end + 1, :) = {sprintf('glide approach at %.1f m/s (1.3 Vs) and landing', Vapp), t6, hc, 0, 0, Vapp * t6};
    Tt = 0; Q = 0; E = 0; tl_ = []; hl_ = []; ql_ = [];
    mission = struct('phase', {}, 't_s', {}, 'h0', {}, 'h1', {}, 'I_motor_batt_A', {}, 'dist_m', {}, 'mAh', {});
    for i = 1:size(ph, 1)
        dt = ph{i, 2}; I = ph{i, 5} + P.I_avionics; dq = I * dt / 3.6;
        tl_ = [tl_, Tt, Tt + dt]; hl_ = [hl_, ph{i, 3}, ph{i, 4}]; ql_ = [ql_, Q, Q + dq]; %#ok<AGROW>
        Tt = Tt + dt; Q = Q + dq; E = E + I * P.Vmid * dt / 3600;
        mission(i) = struct('phase', ph{i, 1}, 't_s', dt, 'h0', ph{i, 3}, 'h1', ph{i, 4}, 'I_motor_batt_A', ph{i, 5}, ...
            'dist_m', ph{i, 6}, 'mAh', dq);
    end
    mi = struct('phases', mission, 'total_s', Tt, 'limit_s', 180, 'loaded_before_release_s', tl, ...
        'rule_loaded_min_s', 30, 'mAh_used', Q, 'mAh_available_80pct', 800, 'Wh_used', E, ...
        'distance_m', sum([mission.dist_m]), 'margin_mAh', 800 - Q, 'circuit_height_m', hc, 'release_zone_m', 40);
    RP.(PN{ip}) = struct('name', prop.name, 'performance', perf, 'cruise', cr, 'turns', tu, 'launch', la, 'mission', mi);
    FG.(PN{ip}) = struct('curves', curves, 'sims', sims, 'tl', tl_, 'hl', hl_, 'ql', ql_, 'Tf', Tf, 'If', If);
    fprintf('%s: Vmax %.1f/%.1f, ROC %.2f/%.2f m/s, cruise %.2f A, min throw %.1f m/s, mission %.0f s %.0f mAh\n', ...
        prop.name, perf.loaded_rho115.V_max_level, perf.empty_rho115.V_max_level, perf.loaded_rho115.ROC_max, ...
        perf.empty_rho115.ROC_max, cr.loaded.I_batt_A, la.min_throw_rho115, Tt, Q);
end
R.props = RP;
R.baseline_prop = '9x6';                           % M5-2 (user, 2026-12-01): 9x6 replaces 10x5
R.performance = RP.p9x6.performance; R.cruise = RP.p9x6.cruise; R.turns = RP.p9x6.turns;
R.launch = RP.p9x6.launch; R.mission = RP.p9x6.mission;

%% 5. V-n diagram (venue air): D-064 limit loads, ultimate = 1.5 x limit
nplus = 4; nminus = -2; FSu = 1.5;
CLmin = -0.6;                                     % negative wing CLmax (est.)
Ude = 5.0;                                        % design gust at VC (est.); half at VD (FAR 23.333 ratio 50/25 ft/s)
wb = K.structure.cases(contains({K.structure.cases.case}, 'Wing box'));
ncapU = 6 * wb(1).min_margin;                     % wing box ultimate capacity (FEA: n 6 ultimate x margin)
aCLa = A.cases.loaded.derivatives.CLa;
for ci = 1:2
    cs = cases{ci}; W = m.(cs) * g; WS = W / Sw;
    VC = R.performance.(sprintf('%s_rho115', cs)).V_max_level; VD = 1.25 * VC;
    mug = 2 * WS / (1.15 * c * aCLa * g); Kg = 0.88 * mug / (5.3 + mug);
    slope = Kg * 1.15 * Ude * aCLa / (2 * WS);    % dn per m/s for the 5 m/s gust
    Vra = min(nplus - 1, 1 - nminus) / slope;     % rough-air speed: 5 m/s gusts stay inside the limits below it
    vn.(cs) = struct('VS1', sqrt(2 * WS / (1.15 * CLmax)), 'VA', sqrt(2 * WS * nplus / (1.15 * CLmax)), ...
        'VG', sqrt(2 * WS * nminus / (1.15 * CLmin)), 'VC', VC, 'VD', VD, 'n_plus', nplus, 'n_minus', nminus, ...
        'n_ult_plus', FSu * nplus, 'n_ult_minus', FSu * nminus, 'CLmin', CLmin, 'Ude_C', Ude, 'Ude_D', Ude / 2, ...
        'mu_g', mug, 'Kg', Kg, 'n_gust_C_pos', 1 + slope * VC, 'n_gust_C_neg', 1 - slope * VC, ...
        'n_gust_D_pos', 1 + slope / 2 * VD, 'n_gust_D_neg', 1 - slope / 2 * VD, 'V_rough_air', Vra, ...
        'gust_inside_at_VC', 1 + slope * VC <= nplus && 1 - slope * VC >= nminus);
    fprintf('V-n %s: VA %.1f VC %.1f VD %.1f; gust at VC %+.2f / %+.2f; rough-air speed %.1f m/s\n', cs, ...
        vn.(cs).VA, VC, VD, 1 + slope * VC, 1 - slope * VC, Vra);
end
vn.wing_box_ultimate_capacity_loaded = ncapU;
vn.note = sprintf(['D-064: limit loads, ultimate = 1.5 x limit; limit n +%d / %d (ultimate +%d / %d). The wing box ' ...
    'FEA ran n = 6 as the ultimate case (margin %.2f), so its ultimate capacity is n = %.1f at the loaded mass'], ...
    nplus, nminus, FSu * nplus, FSu * nminus, wb(1).min_margin, ncapU);
R.vn = vn;

%% 6. Sanity checks
T_af = readtable(fullfile(repo, 'analysis', 'aero', 'airfoil', 'airfoil_metrics.csv'), 'TextType', 'string');
r200 = T_af(T_af.airfoil == "SD7062" & T_af.Re == 200000, :);
r150 = T_af(T_af.airfoil == "SD7062" & T_af.Re == 150000, :);
a0 = r200.cla; eta = a0 / (2 * pi);
aw = 2 * pi * AR / (2 + sqrt(4 + AR^2 / eta^2));
St = K.dimensions.stab_area_m2; ARt = (K.dimensions.stab_span_mm / 1e3)^2 / St;
at = 2 * pi * ARt / (2 + sqrt(4 + ARt^2));
deda = 2 * aw / (pi * AR);
atot = aw + at * St / Sw * 0.9 * (1 - deda);
eRay = 1.78 * (1 - 0.045 * AR^0.68) - 0.64;
CLhand = 0.9 * r150.clmax;
R.sanity = struct('a0_section_per_rad', a0, 'CLa_wing_helmbold', aw, 'CLa_total_hand', atot, ...
    'CLa_avl', aCLa, 'CLa_diff_pct', 100 * (aCLa / atot - 1), 'e_raymer', eRay, ...
    'e_avl_trefftz_loaded', A.cases.loaded.trim.e_trefftz, 'e_polar_fit', pol.loaded.e, ...
    'CLmax_hand_0p9_clmax', CLhand, 'clmax_xfoil_150k', r150.clmax, 'CLmax_avl_trimmed', CLmax, ...
    'Vs_hand_loaded_105', sqrt(2 * m.loaded * g / (1.05 * Sw * CLhand)), ...
    'Vs_avl_loaded_105', R.performance.loaded_rho105.Vs);

%% 7. results.json
R.inputs = struct('mass_loaded_kg', m.loaded, 'mass_empty_kg', m.empty, 'S', Sw, 'b', b, 'c', c, 'AR', AR, ...
    'CLmax_trimmed', CLmax, 'V_cruise', VCRUISE, 'motor', P, ...
    'prop_data', 'UIUC Propeller Data Site vol. 1: APC Thin Electric 10x5, 9x6, 9x4.5 (static + J-runs near 6700 rpm), scaled to the DYS measured static CT, CP');
R.generated_by = 'analysis/performance/performance.m';
fid = fopen(fullfile(here, 'results.json'), 'w'); fprintf(fid, '%s', jsonencode(R, 'PrettyPrint', true)); fclose(fid);

% Sampled model outputs for the vector figures in the abstract.
figure_data = struct();
for ip = 1:numel(PN)
    prop = PN{ip};
    figure_data.(prop).throttle = [V, FG.(prop).Tf(:, 2), FG.(prop).If(:, 2)];  % V, thrust, current (venue)
    for V0 = 6:10
        s = FG.(prop).sims.(sprintf('r2_v%d', V0));
        figure_data.(prop).launch(V0 - 5) = struct('throw_mps', V0, 'trace', [s.t, s.h]);
    end
end
fid = fopen(fullfile(here, 'figure_data.json'), 'w'); fwrite(fid, jsonencode(figure_data)); fclose(fid);

%% 8. Figures (10x5 = solid categorical slots 1-2, 9x6 = slots 3-4)
lim = @(ax, y, txt, ha, va) yline(ax, y, '--', txt, 'Color', S.INK2, 'FontSize', 7, 'LineWidth', 0.9, ...
    'HandleVisibility', 'off', 'LabelHorizontalAlignment', ha, 'LabelVerticalAlignment', va);
% drag polar
[f, ax] = mkfig(S, S.W_HALF + 0.6, 2.6, 1);
plot(ax, pol.loaded.CD, pol.loaded.CL, 'o', 'Color', S.C(1, :), 'MarkerSize', 3.5, 'DisplayName', 'AVL + parasite, loaded CG');
cc = linspace(0, 1.4, 50);
plot(ax, pol.loaded.CD0 + pol.loaded.K * cc.^2, cc, '-', 'Color', S.C(2, :), 'LineWidth', S.LW, ...
    'DisplayName', sprintf('fit C_D = %.4f + %.4f C_L^2', pol.loaded.CD0, pol.loaded.K));
xlabel(ax, 'C_D'); ylabel(ax, 'C_L'); title(ax, 'Trimmed drag polar');
legend(ax, 'Location', 'southeast', 'Box', 'off');
savefig_(f, fullfile(figdir, 'drag_polar_fit'));
% power required and available (venue)
[f, ax] = mkfig(S, S.W_FULL, 2.7, 2);
for ci = 1:2
    a = ax(ci);
    for k = 1:2
        cv = FG.p10x5.curves.(sprintf('%s_rho%03d', cases{ci}, round(100 * RHO(k))));
        plot(a, cv.V(cv.ok), cv.Preq(cv.ok), '-', 'Color', S.C(k, :), 'LineWidth', S.LW, 'DisplayName', ['required, ' RHOLAB{k}]);
    end
    for ip = 1:2
        cv = FG.(PN{ip}).curves.(sprintf('%s_rho115', cases{ci}));
        plot(a, cv.V, cv.Pav, '-', 'Color', S.C(ip + 2, :), 'LineWidth', S.LW, ...
            'DisplayName', sprintf('available T V, %s, Chennai 1.15', pr.(PN{ip}).name));
    end
    xline(a, VCRUISE.(cases{ci}), '--', sprintf('cruise %.0f m/s', VCRUISE.(cases{ci})), 'Color', S.INK2, ...
        'FontSize', 7, 'LineWidth', 0.9, 'HandleVisibility', 'off', 'LabelVerticalAlignment', 'bottom');
    xlim(a, [4 26]); ylim(a, [0 120]);
    xlabel(a, 'airspeed (m/s)'); ylabel(a, 'power to the air (W)');
    title(a, sprintf('(%s) %s, %.0f g', char('a' + ci - 1), cases{ci}, 1e3 * m.(cases{ci})));
end
lg = legend(ax(1), 'Box', 'off', 'FontSize', 6.5, 'NumColumns', 2); lg.Layout.Tile = 'south';
savefig_(f, fullfile(figdir, 'power_vs_speed'));
% propulsion: thrust and current vs airspeed, both props, venue, mid pack; fresh-pack static points
[f, ax] = mkfig(S, S.W_FULL, 2.7, 2);
for ip = 1:2
    plot(ax(1), V, FG.(PN{ip}).Tf(:, 2), '-', 'Color', S.C(ip, :), 'LineWidth', S.LW, ...
        'DisplayName', sprintf('thrust %s, 11.1 V pack', pr.(PN{ip}).name));
    plot(ax(1), 0, TWt(ip).venue_fresh_g * g / 1e3, 'o', 'Color', S.C(ip, :), 'MarkerFaceColor', S.C(ip, :), ...
        'DisplayName', sprintf('static %s, fresh 12.6 V pack', pr.(PN{ip}).name));
    plot(ax(2), V, FG.(PN{ip}).If(:, 2), '-', 'Color', S.C(ip, :), 'LineWidth', S.LW, 'DisplayName', pr.(PN{ip}).name);
end
cv = FG.p10x5.curves.loaded_rho115; plot(ax(1), cv.V(cv.ok), cv.D(cv.ok), '-', 'Color', S.C(3, :), 'LineWidth', S.LW, 'DisplayName', 'drag, loaded');
cv = FG.p10x5.curves.empty_rho115; plot(ax(1), cv.V(cv.ok), cv.D(cv.ok), '-', 'Color', S.C(4, :), 'LineWidth', S.LW, 'DisplayName', 'drag, empty');
lim(ax(1), 1.5 * m.empty * g, 'T/W 1.5 (empty) rule', 'right', 'top');
xlabel(ax(1), 'airspeed (m/s)'); ylabel(ax(1), 'force (N)'); title(ax(1), '(a) thrust and drag, full throttle');
lg = legend(ax(1), 'Box', 'off', 'FontSize', 6.5, 'NumColumns', 3); lg.Layout.Tile = 'south';
xlabel(ax(2), 'airspeed (m/s)'); ylabel(ax(2), 'battery current (A)'); title(ax(2), '(b) battery current, full throttle');
legend(ax(2), 'Location', 'southwest', 'Box', 'off');
xlim(ax(1), [-0.5 26]); xlim(ax(2), [0 26]); ylim(ax(1), [0 12]);
savefig_(f, fullfile(figdir, 'propulsion'));
% climb rate (venue)
[f, ax] = mkfig(S, S.W_HALF + 0.8, 2.6, 1); k2 = 0;
for ip = 1:2
    for ci = 1:2
        k2 = k2 + 1; cv = FG.(PN{ip}).curves.(sprintf('%s_rho115', cases{ci}));
        plot(ax, cv.V(cv.ok), cv.roc(cv.ok), '-', 'Color', S.C(k2, :), 'LineWidth', S.LW, ...
            'DisplayName', sprintf('%s, %s', pr.(PN{ip}).name, cases{ci}));
    end
end
yline(ax, 0, '-', 'Color', S.INK2, 'LineWidth', 0.6, 'HandleVisibility', 'off');
xlabel(ax, 'airspeed (m/s)'); ylabel(ax, 'rate of climb (m/s)'); title(ax, 'Full-throttle climb (Chennai 1.15)');
legend(ax, 'Location', 'northeast', 'Box', 'off', 'FontSize', 6.5); xlim(ax, [4 26]);
savefig_(f, fullfile(figdir, 'climb_rate'));
% hand launch: height vs time, both props (venue)
[f, ax] = mkfig(S, S.W_FULL, 2.7, 2);
for ip = 1:2
    for V0 = 6:10
        s = FG.(PN{ip}).sims.(sprintf('r2_v%d', V0));
        plot(ax(ip), s.t, s.h, '-', 'Color', S.C(V0 - 5, :), 'LineWidth', S.LW, 'DisplayName', sprintf('throw %d m/s', V0));
    end
    lim(ax(ip), L.clearance_m, 'clearance 0.3 m', 'right', 'bottom');
    xlabel(ax(ip), 'time after release (s)'); ylabel(ax(ip), 'height (m)'); ylim(ax(ip), [0 3]); xlim(ax(ip), [0 1.8]);
    title(ax(ip), sprintf('(%s) %s propeller, min. throw %.1f m/s', char('a' + ip - 1), pr.(PN{ip}).name, ...
        RP.(PN{ip}).launch.min_throw_rho115));
end
lg = legend(ax(1), 'Box', 'off', 'FontSize', 6.5, 'NumColumns', 5); lg.Layout.Tile = 'south';
savefig_(f, fullfile(figdir, 'hand_launch'));
% mission time line, both props
[f, ax] = mkfig(S, S.W_FULL, 2.7, 2);
for ip = 1:2
    plot(ax(1), FG.(PN{ip}).tl, FG.(PN{ip}).hl, '-', 'Color', S.C(ip, :), 'LineWidth', S.LW, 'DisplayName', pr.(PN{ip}).name);
    plot(ax(2), FG.(PN{ip}).tl, FG.(PN{ip}).ql, '-', 'Color', S.C(ip, :), 'LineWidth', S.LW, 'DisplayName', pr.(PN{ip}).name);
end
xline(ax(1), RP.p9x6.mission.loaded_before_release_s, '--', 'release', 'Color', S.INK2, 'FontSize', 7, 'LineWidth', 0.9, 'HandleVisibility', 'off');
xline(ax(1), 180, '--', '3 min limit', 'Color', S.INK2, 'FontSize', 7, 'LineWidth', 0.9, 'HandleVisibility', 'off');
xlabel(ax(1), 'time (s)'); ylabel(ax(1), 'height (m)'); title(ax(1), '(a) height');
xlim(ax(1), [0 190]); ylim(ax(1), [0 25]); legend(ax(1), 'Location', 'south', 'Box', 'off');
lim(ax(2), 800, '80 % of 1000 mAh', 'right', 'bottom');
xlabel(ax(2), 'time (s)'); ylabel(ax(2), 'charge used (mAh)'); title(ax(2), '(b) battery charge used');
xlim(ax(2), [0 190]); ylim(ax(2), [0 900]); legend(ax(2), 'Location', 'northwest', 'Box', 'off');
savefig_(f, fullfile(figdir, 'mission_timeline'));
% V-n
[f, ax] = mkfig(S, S.W_FULL, 3.0, 2);
for ci = 1:2
    a = ax(ci); v = vn.(cases{ci}); WS = m.(cases{ci}) * g / Sw;
    Vp = linspace(0, v.VA, 80); Vn_ = linspace(0, v.VG, 80);
    ex = [Vp, v.VD, v.VD, v.VC, fliplr(Vn_(Vn_ <= v.VG))];
    ey = [0.5 * 1.15 * Vp.^2 * CLmax / WS, nplus, 0, nminus, fliplr(0.5 * 1.15 * Vn_.^2 * CLmin / WS)];
    plot(a, ex, ey, '-', 'Color', S.C(1, :), 'LineWidth', S.LW, 'DisplayName', 'manoeuvre envelope (limit)');
    plot(a, [0 v.VC v.VD], [1 v.n_gust_C_pos v.n_gust_D_pos], '-', 'Color', S.C(2, :), 'LineWidth', 1.1, ...
        'DisplayName', sprintf('gust %.0f / %.1f m/s', Ude, Ude / 2));
    plot(a, [0 v.VC v.VD], [1 v.n_gust_C_neg v.n_gust_D_neg], '-', 'Color', S.C(2, :), 'LineWidth', 1.1, 'HandleVisibility', 'off');
    lim(a, nplus, sprintf('limit +%d', nplus), 'left', 'top');
    lim(a, nminus, sprintf('limit %d', nminus), 'left', 'top');
    lim(a, FSu * nplus, sprintf('ultimate +%d', FSu * nplus), 'left', 'top');
    lim(a, FSu * nminus, sprintf('ultimate %d', FSu * nminus), 'left', 'bottom');
    if ci == 1
        lim(a, ncapU, sprintf('wing box ultimate capacity %.1f (FEA)', ncapU), 'left', 'top');
    end
    xline(a, v.VA, ':', 'V_A', 'Color', S.INK2, 'FontSize', 7, 'HandleVisibility', 'off');
    xline(a, v.VC, ':', 'V_C', 'Color', S.INK2, 'FontSize', 7, 'HandleVisibility', 'off');
    xline(a, v.VD, ':', 'V_D', 'Color', S.INK2, 'FontSize', 7, 'HandleVisibility', 'off');
    if v.V_rough_air < v.VD
        xline(a, v.V_rough_air, '--', sprintf('rough-air %.1f', v.V_rough_air), 'Color', S.INK2, 'FontSize', 7, ...
            'LineWidth', 0.9, 'HandleVisibility', 'off', 'LabelVerticalAlignment', 'bottom');
    end
    xlabel(a, 'airspeed (m/s), ρ 1.15'); ylabel(a, 'load factor n');
    title(a, sprintf('(%s) %s, %.0f g', char('a' + ci - 1), cases{ci}, 1e3 * m.(cases{ci})));
    ylim(a, [-3.6 9]); xlim(a, [0 1.05 * v.VD]);
end
lg = legend(ax(1), 'Box', 'off', 'FontSize', 6.5, 'NumColumns', 2); lg.Layout.Tile = 'south';
savefig_(f, fullfile(figdir, 'vn_diagram'));
close all;
disp('done: results.json and fig/');

%% ---------------------------------------------------------------- local functions
function p = uiucprop(folder, fstatic, fruns, Din, CTcal, CPcal, name)
% UIUC CT(J), CP(J): static point at the highest rpm + J-runs, scaled so J = 0 gives the calibrated CT, CP
st = readmatrix(fullfile(folder, fstatic), 'NumHeaderLines', 1);
J = 0; CT = st(end, 2); CP = st(end, 3);
for i = 1:numel(fruns)
    r = readmatrix(fullfile(folder, fruns{i}), 'NumHeaderLines', 1);
    r = r(r(:, 1) > max(J), :);
    J = [J; r(:, 1)]; CT = [CT; r(:, 2)]; CP = [CP; r(:, 3)]; %#ok<AGROW>
end
p = struct('name', name, 'D', Din * 0.0254, 'J', J, 'CT', CT * CTcal / st(end, 2), 'CP', CP * CPcal / st(end, 3), ...
    'kCT', CTcal / st(end, 2), 'kCP', CPcal / st(end, 3), 'CTu0', st(end, 2), 'CPu0', st(end, 3));
end

function o = opoint(P, pr, V, rho, d, Voc, Rp)
% operating point: airspeed V, throttle d (ideal buck ESC), pack open-circuit Voc with resistance Rp
Vbus = Voc; Ib = 0;
for it = 1:50
    f = @(n) P.Kt * ((d * Vbus - 2 * pi * n / P.Kvr) / P.R - P.I0) - ptorque(pr, n, V, rho);
    n0 = P.Kvr * d * Vbus / (2 * pi);
    n = fzero(f, [1, n0 * 0.999]);
    Im = (d * Vbus - 2 * pi * n / P.Kvr) / P.R;
    Ibn = d * Im; Vbus = Voc - Ibn * Rp;
    if abs(Ibn - Ib) < 1e-5, Ib = Ibn; break; end
    Ib = Ibn;
end
[CT, ~] = pcoef(pr, V / (n * pr.D));
o.n = n; o.T = CT * rho * n^2 * pr.D^4; o.Im = Im; o.Ib = Ib; o.Pb = Vbus * Ib; o.Vbus = Vbus;
end

function Q = ptorque(pr, n, V, rho)
[~, CP] = pcoef(pr, V / (n * pr.D));
Q = CP * rho * n^2 * pr.D^5 / (2 * pi);
end

function [CT, CP] = pcoef(pr, J)
J = min(max(J, 0), pr.J(end));
CT = interp1(pr.J, pr.CT, J, 'pchip'); CP = interp1(pr.J, pr.CP, J, 'pchip');
end

function o = cruise(P, pr, pl, W, Sw, rho, V, Voc, Rp)
CL = 2 * W / (rho * V^2 * Sw); CD = pl.CD0 + pl.K * CL^2; D = 0.5 * rho * V^2 * Sw * CD;
f = @(d) getfield(opoint(P, pr, V, rho, d, Voc, Rp), 'T') - D; %#ok<GFLD>
if f(1) < 0, d = 1; else, d = fzero(f, [0.15, 1]); end
o = opoint(P, pr, V, rho, d, Voc, Rp); o.d = d; o.CL = CL; o.CD = CD; o.T = D;
end

function s = launchsim(par, V0, L)
opts = odeset('Events', @(t, y) ground(t, y, par.Vy), 'MaxStep', 0.01);
[t, y] = ode45(@(t, y) eom(t, y, par), [0 6], [0; L.h0; V0; deg2rad(L.gamma0_deg)], opts);
s.t = t; s.x = y(:, 1); s.h = y(:, 2); s.V = y(:, 3); s.gam = y(:, 4);
s.hmin = min(s.h); s.hit = any(s.h <= 1e-6);
i = find(s.V >= par.Vsafe, 1);
if isempty(i), s.tsafe = NaN; s.xsafe = NaN; else, s.tsafe = t(i); s.xsafe = s.x(i); end
end

function [v, term, dir] = ground(~, y, Vy)
v = [y(2); y(3) - Vy]; term = [1; 1]; dir = [-1; 1];   % ground, or climb speed reached
end

function vmin = minthrow(par, L)
lo = 3; hi = 14;
for it = 1:30
    mid = 0.5 * (lo + hi); s2 = launchsim(par, mid, L);
    if s2.hmin >= L.clearance_m, hi = mid; else, lo = mid; end
end
vmin = hi;
end

function dy = eom(~, y, p)
V = max(y(3), 1); gam = y(4); q = 0.5 * p.rho * V^2;
CLy = 2 * p.W / (p.rho * p.Vy^2 * p.S);
CLlev = 2 * p.W / (p.rho * V^2 * p.S);                     % pilot: hold level (alpha capped short of stall)
CL = min(p.CLcap, max(CLlev, CLy));                         % while accelerating to Vy, then climb at Vy's CL
CD = p.CD0 + p.K * CL^2;
a = deg2rad(interp1(p.aCL(:, 1), p.aCL(:, 2), CL, 'linear', 'extrap'));
T = p.T(V);
dy = [V * cos(gam); V * sin(gam); (T * cos(a) - q * p.S * CD) / p.m - 9.81 * sin(gam); ...
      ((q * p.S * CL + T * sin(a)) / p.m - 9.81 * cos(gam)) / V];
end

function [f, ax] = mkfig(S, w, h, n)
f = figure('Units', 'inches', 'Position', [1 1 w h], 'Color', 'w', 'Visible', 'off');
tl = tiledlayout(f, 1, n, 'TileSpacing', 'compact', 'Padding', 'compact');
for i = 1:n
    ax(i) = nexttile(tl); %#ok<AGROW>
    S.applyAxes(ax(i));
    ax(i).TitleHorizontalAlignment = 'left';
    hold(ax(i), 'on');
end
end

function savefig_(f, p)
exportgraphics(f, [p '.png'], 'Resolution', 300);
exportgraphics(f, [p '.pdf'], 'ContentType', 'vector');
close(f);
end
