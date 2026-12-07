%% RELEASE_ANALYSIS  Drain, forces, CG during the release and slosh of the rev B water reservoir.
% Run in MATLAB (run_matlab_file): writes results.json and fig/*.png|pdf in this folder.
% Inputs (generated, never typed): inputs.json (python analysis/release/export_inputs.py: res_params geometry placed
% as in the Fusion model, key_numbers.json, AVL results) and ../cg/mass_items.json (python analysis/cg/export_masses.py,
% the p2_cg method). Every value that is not from those files or a cited source is marked (est.) here and in README.md.
% Frame: X aft from the wing LE, Y right, Z up, mm. Pitch theta > 0 = nose up (the neck end, aft, is low).

here = fileparts(mfilename('fullpath'));
repo = fullfile(here, '..', '..');
addpath(fullfile(repo, 'abstract', 'style'));
S = figstyle();
I = jsondecode(fileread(fullfile(here, 'inputs.json')));
MI = jsondecode(fileread(fullfile(repo, 'analysis', 'cg', 'mass_items.json')));
figdir = fullfile(here, 'fig'); if ~exist(figdir, 'dir'), mkdir(figdir); end
R = struct();   % results

%% ---------------- constants and sources ----------------
g = 9.81;
rho_w = I.bottle.water_g / I.bottle.water_ml * 1000;   % 996 kg/m3 (brief R4: 1000 mL = 996 g at 28-30 C)
rho_a = I.aero.cruise_loaded.rho;                      % 1.15 kg/m3, Chennai design density (KEY_NUMBERS)
V_cr = I.aero.cruise_loaded.V;                         % 14 m/s loaded cruise (KEY_NUMBERS)
q_cr = 0.5 * rho_a * V_cr^2;

% outlet (res_params): bore D14, flange top R38.5 (lip 1.2 above the inner wall), seat face (bore exit) Z -107
D_o = I.outlet.bore_d; A_o = pi/4 * (D_o/1000)^2;
Cd_lo = 0.60; Cd_hi = 0.80;            % short orifice L/D ~0.6: sharp entry 0.61 (Lichtarowicz 1965); rounded entry 0.8
% vent (res_params P11d cap): 6 holes D1.5 under a silicone umbrella flap
A_v_design = I.vent.holes * pi/4 * I.vent.hole_d^2;   % mm2
Cd_v = 0.60;                            % (est.) sharp holes
p_crack_nom = 50;                       % Pa (est.) umbrella opening pressure; swept 0-400 Pa
C_wallis = 0.725;                       % flooding constant, sharp-edged opening (Wallis 1969) for the no-vent glug mode
C_weir = 0.60;                          % (est.) circular-crest weir coefficient at the bore entry (end of drain)
film_gpm2 = 20;  film_range = [10 40];  % (est.) water left as drops/film on the PET wall, g/m2

%% ---------------- bottle geometry (slices along X) ----------------
prof = I.bottle.profile_outer; wall = I.bottle.wall;
du = 0.5; u = (du/2 : du : prof(end,1))';
r_in = interp1(prof(:,1), prof(:,2), u) - wall;
r_in(u > I.bottle.neck_y(1)) = I.bottle.neck_bore_d/2;
Xs = I.bottle.base_x + u; Zax = I.bottle.axis_z;
hp = I.bottle.punt_h; ap = I.bottle.punt_r; Rs = (ap^2 + hp^2) / (2*hp);
r_p = zeros(size(u)); k = u < hp; r_p(k) = sqrt(max(Rs^2 - (Rs - hp + u(k)).^2, 0));   % base dome (punt)
G = struct('u', u, 'du', du, 'r', r_in, 'rp', r_p, 'X', Xs, 'Zax', Zax);
R.bottle.inner_volume_ml = sum(pi * (r_in.^2 - r_p.^2)) * du / 1000;
R.bottle.inner_area_m2 = (sum(2*pi*r_in)*du + pi*r_in(1)^2 + pi*(r_in(end)^2)) * 1e-6;
R_in_cyl = prof(3,2) - wall;
R.bottle.ullage_ml = R.bottle.inner_volume_ml - I.bottle.water_ml;

lip_z  = Zax - I.outlet.flange_top_r;          % -98.5: bore entry (lip) Z
exit_z = I.outlet.seat_z;                      % -107: bore exit (seat face)
x_o = I.outlet.x;

%% ---------------- drain cases ----------------
cases = { % name, n, theta, Cd, vent area mm2, p_crack, vented?
    'n 1.0, 0 deg, Cd 0.6',   1.0, 0, Cd_lo, A_v_design, p_crack_nom, true
    'n 1.0, 3 deg, Cd 0.6',   1.0, 3, Cd_lo, A_v_design, p_crack_nom, true
    'n 1.0, 5 deg, Cd 0.6',   1.0, 5, Cd_lo, A_v_design, p_crack_nom, true
    'n 0.8, 0 deg, Cd 0.6',   0.8, 0, Cd_lo, A_v_design, p_crack_nom, true
    'n 0.8, 3 deg, Cd 0.6',   0.8, 3, Cd_lo, A_v_design, p_crack_nom, true
    'n 0.8, 5 deg, Cd 0.6',   0.8, 5, Cd_lo, A_v_design, p_crack_nom, true
    'n 1.0, 0 deg, Cd 0.8',   1.0, 0, Cd_hi, A_v_design, p_crack_nom, true
    'n 1.0, 3 deg, Cd 0.8',   1.0, 3, Cd_hi, A_v_design, p_crack_nom, true
    'n 1.0, 5 deg, Cd 0.8',   1.0, 5, Cd_hi, A_v_design, p_crack_nom, true
    'n 0.8, 0 deg, Cd 0.8',   0.8, 0, Cd_hi, A_v_design, p_crack_nom, true
    'n 0.8, 3 deg, Cd 0.8',   0.8, 3, Cd_hi, A_v_design, p_crack_nom, true
    'n 0.8, 5 deg, Cd 0.8',   0.8, 5, Cd_hi, A_v_design, p_crack_nom, true
    'n 1.0, 0 deg, Cd 0.6, ideal vent', 1.0, 0, Cd_lo, Inf, 0, true
    'n 1.0, 0 deg, Cd 0.6, no vent (glug)', 1.0, 0, Cd_lo, 0, Inf, false };
P = struct('rho_w', rho_w, 'rho_a', rho_a, 'g', g, 'A_o', A_o, 'D_o', D_o/1000, 'Cd_v', Cd_v, ...
           'C_wallis', C_wallis, 'C_weir', C_weir, 'lip_z', lip_z, 'exit_z', exit_z, 'x_o', x_o);
tabs = containers.Map('KeyType', 'double', 'ValueType', 'any');
D = struct([]);
for i = 1:size(cases, 1)
    th = cases{i,3};
    if ~isKey(tabs, th), tabs(th) = geomTable(G, th); end
    T = tabs(th);
    out = drain(T, P, th, cases{i,2}, cases{i,4}, cases{i,5}, cases{i,6}, cases{i,7}, I.bottle.water_ml);
    out.name = cases{i,1}; out.n = cases{i,2}; out.theta = th; out.Cd = cases{i,4};
    D = [D, out]; %#ok<AGROW>
end
film_g = film_gpm2 * R.bottle.inner_area_m2;
for i = 1:numel(D)
    R.drain.cases(i) = struct('name', D(i).name, 'n', D(i).n, 'pitch_deg', D(i).theta, 'Cd', D(i).Cd, ...
        't_drain_s', round(D(i).t_drain, 2), 't_95pct_s', round(D(i).t95, 2), ...
        'residual_puddle_g', round(D(i).res_g, 2), 'residual_with_film_g', round(D(i).res_g + film_g, 2), ...
        'drainable_left_at_15s_g', round(max(interp1(D(i).t, D(i).V, min(15, D(i).t(end))) * rho_w * 1e-6 - D(i).res_g, 0), 2));
end
R.drain.definition = 't_drain = time until the water left is within 2 g of the final (undrainable) residual';
R.drain.film_g_est = round(film_g, 2);
R.drain.vent_area_mm2 = A_v_design;
R.drain.limit_s = 15; R.drain.residual_limit_g = 10;
worst = D(7:12); [~, iw] = max([worst.t_drain]);   % M5-1: rounded bore entry (Cd 0.8) is the design; sharp-entry rows kept as 'before'
R.drain.worst_case = worst(iw).name; R.drain.worst_t_s = round(worst(iw).t_drain, 2);
R.drain.nominal_t_s = round(D(7).t_drain, 2);
R.drain.before_sharp_entry_nominal_t_s = round(D(1).t_drain, 2);
R.drain.before_sharp_entry_worst_t_s = round(max([D(1:6).t_drain]), 2);
R.drain.worst_t95_s = round(max([worst.t95]), 2);
R.drain.worst_left_at_15s_g = max([R.drain.cases(1:12).drainable_left_at_15s_g]);

% residual against pitch
th_sweep = -6:0.25:10; res_sweep = zeros(size(th_sweep));
for j = 1:numel(th_sweep)
    T = geomTable(G, th_sweep(j));
    [Hlip, ~] = lipExit(P, th_sweep(j));
    res_sweep(j) = interp1(T.zeta, T.V, Hlip) * rho_w * 1e-6;   % g (mm3 -> g)
end
R.residual.pitch_deg = th_sweep; R.residual.puddle_g = round(res_sweep, 2);
R.residual.at = struct('m3', round(interp1(th_sweep, res_sweep, -3), 2), 'p0', round(interp1(th_sweep, res_sweep, 0), 2), ...
    'p3', round(interp1(th_sweep, res_sweep, 3), 2), 'p5', round(interp1(th_sweep, res_sweep, 5), 2));
R.residual.max_0_3deg_with_film_g = round(max(res_sweep(th_sweep >= 0 & th_sweep <= 3)) + film_g, 2);
R.residual.pitch_band_ok_deg = [min(th_sweep(res_sweep + film_g < 10)), max(th_sweep(res_sweep + film_g < 10))];

% vent sweep: drain time against the vent area and the opening pressure (n 1, 0 deg, Cd 0.6)
Av_sweep = [2 3 4 6 8 10.6 13 16 20 25 30 40]; pc_sweep = [0 50 150 400];
tv = zeros(numel(pc_sweep), numel(Av_sweep)); T0 = tabs(0);
for a = 1:numel(Av_sweep)
    for b = 1:numel(pc_sweep)
        o = drain(T0, P, 0, 1.0, Cd_lo, Av_sweep(a), pc_sweep(b), true, I.bottle.water_ml);
        tv(b, a) = o.t_drain;
    end
end
R.vent.area_sweep_mm2 = Av_sweep; R.vent.p_crack_Pa = pc_sweep; R.vent.t_drain_s = round(tv, 2);
% vent area for < 5 % flow loss: 2 (Cd A_o)^2 k / rho_w < 0.1 (k = rho_a / (2 (Cd_v A_v)^2))
R.vent.area_for_5pct_loss_mm2 = round(sqrt(rho_a / rho_w / 0.1) * Cd_lo / Cd_v * (A_o * 1e6), 1);
R.vent.head_at_end_Pa = round(rho_w * g * (lip_z - exit_z) / 1000, 0);
R.vent.no_vent_t_s = round(D(end).t_drain, 1);
R.vent.ideal_vent_t_s = round(D(end-1).t_drain, 2);

%% ---------------- forces ----------------
h_max = (Zax + R_in_cyl) - exit_z;            % water top (bottle full) to the seat face, mm
nset = [1 3 10];   % flight 1 g, 3 g manoeuvre (D-064), 10 g belly landing (D-064 limit)
A_seal = pi/4 * (I.outlet.stem_od/1000)^2;    % seal line at the stem OD (D17)
A_fl = ((I.outlet.flange_l - I.outlet.flange_w) * I.outlet.flange_w + pi/4 * I.outlet.flange_w^2 ...
        - pi/4 * D_o^2) * 1e-6;               % inner flange face exposed to the water, m2
for j = 1:numel(nset)
    p = rho_w * nset(j) * g * h_max / 1000;
    R.forces.hydro(j) = struct('n', nset(j), 'pressure_kPa', round(p/1000, 2), 'door_force_N', round(p * A_seal, 3), ...
        'flange_force_N', round(p * A_fl, 2), 'ultimate_door_force_N', round(1.5 * p * A_seal, 3));
end
R.forces.head_mm = round(h_max, 1);
% sun soak bound (rigid bottle, vent shut): water 30 -> 45 C (density 995.65 -> 990.21 kg/m3, IAPWS tables) and gas heating
Vb = R.bottle.ullage_ml; dVw = I.bottle.water_ml * (995.65/990.21 - 1);
p_soak = 101.325 * (318.15/303.15) * Vb / max(Vb - dVw, 1) - 101.325;    % kPa above ambient, rigid-bottle upper bound
R.forces.sun_soak_rigid_bound_kPa = round(p_soak, 1);
R.forces.sun_soak_note = 'upper bound for a rigid bottle; the thin PET wall bulges and relieves most of it (test T5)';

% aero on the door at 14 m/s
A_flap = pi/4 * (I.flap.d/1000)^2;
Cp_cav = 0.5;                                   % (est.) |Cp| in the recessed belly opening
R.forces.aero_closed_N = round(Cp_cav * q_cr * A_flap, 3);
Lf = (I.hinge.x - I.flap.x_range(1)) / 1000;    % hinge to the flap front edge, m (37 mm)
th_open = I.flap.open_angle_stop_deg;
beta = 180 - th_open;                           % flap angle to the flow at the stop (23 deg)
recess = (I.hinge.z - I.belly.z) / 1000;        % hinge above the belly line (6 mm)
exp_len = max(Lf - recess / sind(beta), 0);
CN = @(b) 1.17 * sind(b);                       % flat plate normal force (Hoerner 1965 disc 1.17 at 90 deg; sin law, est.)
F_open = q_cr * CN(beta) * exp_len * (I.flap.d/1000);
R.forces.aero_open_N = round(F_open, 3);
R.forces.q_Pa = round(q_cr, 1);

% gasket preload: flap (PETG beam, hinge - pin) in series with the EVA foam
E_petg = 2.0e9;                                  % Pa (est.; PETG filament datasheets 1.8-2.1 GPa)
b_flap = 0.8 * I.flap.d / 1000;                  % effective width of the disc (est.)
[EI, ~] = flapEI(E_petg, b_flap, I.flap.skin/1000, I.flap.t/1000, I.flap.rib_w/1000, I.flap.rib_pitch/1000);
l_pin = (I.hinge.x - I.latch.release_pin(1)) / 1000;   % 42 mm
b_load = (I.hinge.x - x_o) / 1000;                     % 20 mm
a_load = l_pin - b_load;
k_flap = 3 * EI * l_pin / (a_load^2 * b_load^2);       % simply supported, load at the bore centre
A_face = pi/4 * (I.flap.gasket_d^2 - D_o^2) - pi/4 * (17.4^2 - I.outlet.stem_od^2) - pi/4 * (I.outlet.pocket_d^2 - I.outlet.nut_od^2);
A_ring = pi/4 * (I.outlet.stem_od^2 - D_o^2);           % stem-end ring only (raised seat option)
E_foam = [0.28 0.5 1.4] * 1e6;   % Pa: EV45 secant at 25 % (cited) / nominal (est.) / density-scaled (est.)
delta = [0.2 0.4 0.6] / 1000;    % squeeze set at assembly: min / design (M5-1) / max (est.)
tg = I.flap.gasket_t / 1000;
kg = @(E, A) E * A * 1e-6 / tg;
Fg = @(E, A, d) d / (1/k_flap + 1/kg(E, A));
Fg_nom = Fg(E_foam(2), A_face, delta(2));
Fg_max = Fg(E_foam(3), A_face, delta(3));
Fg_min = Fg(E_foam(1), A_ring, delta(1));
R.forces.gasket = struct('k_flap_N_per_mm', round(k_flap/1000, 1), 'face_area_mm2', round(A_face, 0), ...
    'ring_area_mm2', round(A_ring, 1), 'preload_nom_N', round(Fg_nom, 2), 'preload_min_N', round(Fg_min, 2), ...
    'preload_max_N', round(Fg_max, 2));
% seal check: the squeeze must stay positive under the hydrostatic load (no gap at the seal line)
Fp10 = R.forces.hydro(3).door_force_N; Fp3 = R.forces.hydro(2).door_force_N;
R.forces.seal_margin_10g = round(Fg_nom / Fp10, 2);
R.forces.seal_margin_10g_ult = round(Fg_nom / (1.5 * Fp10), 2);
R.forces.seal_margin_10g_minpreload = round(Fg_min / Fp10, 2);
R.forces.seal_margin_3g = round(Fg_nom / Fp3, 2);
k_ser = 1 / (1/k_flap + 1/kg(E_foam(2), A_face));
R.forces.squeeze_needed_10g_mm = round(Fp10 / k_ser * 1000, 3);
Fg_rec = Fg(E_foam(2), A_face, 0.4e-3);
R.forces.recommended_squeeze_mm = 0.4; R.forces.preload_recommended_N = round(Fg_rec, 2);
R.forces.seal_margin_10g_recommended = round(Fg_rec / Fp10, 2);
R.forces.seal_margin_10g_ult_recommended = round(Fg_rec / (1.5 * Fp10), 2);
R.forces.seal_holds_to_kPa_nominal = round(Fg_nom / A_seal / 1000, 1);
R.forces.seal_holds_to_kPa_recommended = round(Fg_rec / A_seal / 1000, 1);

% latch pin load, friction and servo
m_flap = I.flap.mass_g / 1000;
M_spring0 = 2.0e-3;               % N m (est.) kick spring torque, closed (0.2 g torsion spring)
Npin = @(Fgk, n, lp) ((Fgk + rho_w*n*g*h_max/1000*A_seal + R.forces.aero_closed_N + m_flap*n*g) * b_load + M_spring0) / lp;
mu_s = [0.30 0.40 0.50];  mu_k = 0.30;   % steel on printed PETG: 0.30-0.40 static (est., forum data), PET 0.20-0.25 dynamic (Roechling, Protolabs); 0.5 = rough print (est.)
T_stall = 1.8 * 9.81 / 100;          % N m, MG90S 1.8 kgf cm at 4.8 V (datasheet)
T_stall6 = 2.2 * 9.81 / 100;         % 6 V
Rarm = I.servo.arm_r / 1000; a0 = abs(I.servo.arm_closed_deg);
F_start = T_stall / (Rarm * cosd(a0));   % lever R cos 45 at the start of the pull
F_min = T_stall / Rarm;                  % smallest available force along the travel (arm at 0 deg)
N_nom = Npin(Fg_nom, 1, l_pin); N_max = Npin(Fg_max, 1, l_pin);
F_req_nom = 2 * mu_s(2) * N_nom;         % friction at the tab hole + the two lug holes (double shear pin)
F_req_worst = 2 * mu_s(3) * N_max;
F_req_kin = 2 * mu_k * N_nom;
R.servo = struct('T_stall_Nm_4V8', round(T_stall, 4), 'T_stall_Nm_6V', round(T_stall6, 4), 'arm_mm', I.servo.arm_r, ...
    'F_avail_start_N', round(F_start, 1), 'F_avail_min_N', round(F_min, 1), 'pin_load_nom_N', round(N_nom, 2), ...
    'pin_load_max_N', round(N_max, 2), 'pull_req_nom_N', round(F_req_nom, 2), 'pull_req_worst_N', round(F_req_worst, 2), ...
    'margin_start_nom', round(F_start / F_req_nom, 2), 'margin_start_worst', round(F_start / F_req_worst, 2), ...
    'margin_travel_kinetic', round(F_min / F_req_kin, 2), 'margin_derated50_worst', round(0.5 * F_start / F_req_worst, 2));
% travel
y_need = I.flap.tab_half_y - I.latch.rp_tip_y;            % tip Y -6 -> beyond the tab edge Y +3.3
y_avail = 2 * I.servo.arm_r * sind(a0);
a_rel = asind(y_need / I.servo.arm_r - sind(a0));         % arm angle at which the pin clears the tab
t_servo = (a_rel + a0) / 60 * 0.10 * 1.3;                 % 0.10 s/60 deg (datasheet, 4.8 V) x 1.3 under load (est.)
t_rx = 0.020;                                             % (est.) one receiver frame
R.servo.travel_need_mm = round(y_need, 2); R.servo.travel_avail_mm = round(y_avail, 2);
R.servo.travel_margin = round(y_avail / y_need, 2); R.servo.arm_angle_at_release_deg = round(a_rel, 1);
R.servo.time_to_unlatch_s = round(t_rx + t_servo, 3);

% safety pin and release pin strength (qualifier landing, full water, 10 g limit, x1.5 ultimate)
l_sp = (I.hinge.x - I.latch.safety_pin(1)) / 1000;
N_sp_ult = 1.5 * Npin(Fg_max, 10, l_sp);
N_rp_ult = 1.5 * Npin(Fg_max, 10, l_pin);
dpin = I.latch.pin_d / 1000; Apin = pi/4 * dpin^2;
tau_pin = N_sp_ult / (2 * Apin);
tau_steel = 300e6;           % (est.) shear strength of a hardened steel pin (music wire >> this)
tab_w = 2 * I.flap.tab_half_y / 1000;
s_bear = N_sp_ult / (dpin * tab_w);
lig = (abs(I.flap.tab_bottom_z - I.latch.safety_pin(2)) - I.latch.hole_d/2) / 1000;
tau_tab = N_sp_ult / (2 * lig * tab_w);
petg_t = 30e6; petg_s = 18e6; petg_b = 45e6;     % printed PETG tensile / shear / bearing (est.)
R.safety_pin = struct('load_ult_N', round(N_sp_ult, 2), 'release_pin_load_ult_N', round(N_rp_ult, 2), ...
    'pin_shear_MPa', round(tau_pin/1e6, 2), 'pin_margin', round(tau_steel/tau_pin, 1), ...
    'tab_bearing_MPa', round(s_bear/1e6, 2), 'tab_bearing_margin', round(petg_b/s_bear, 1), ...
    'tab_shearout_MPa', round(tau_tab/1e6, 2), 'tab_shearout_margin', round(petg_s/tau_tab, 1), ...
    'manual_pull_N_est', round(2 * mu_s(2) * Npin(Fg_nom, 1, l_sp), 2));

%% ---------------- door opening (after the pin clears the tab) ----------------
r_c = b_load;                                         % flap centroid ~ bore centre, 20 mm from the hinge
Ih = 2 * m_flap * (r_c^2 + (I.flap.d/2000)^2 / 4);    % x2 for the water and gasket carried along (est.)
p1 = rho_w * g * h_max / 1000;
Qj = Cd_lo * A_o * sqrt(2 * g * h_max / 1000); vj = Qj / (Cd_lo * A_o);
op = struct('Ih', Ih, 'm', m_flap, 'rc', r_c, 'g', g, 'F0', p1 * A_seal, 'gap_full', D_o/4/1000, 'b', b_load, ...
    'Fj', rho_w * Qj * vj, 'M_s', M_spring0, 'q', q_cr, 'Lf', Lf, 'w', I.flap.d/1000, 'recess', recess, ...
    'th_stop', deg2rad(th_open));
opts = odeset('Events', @(t, y) stopEvent(t, y, op), 'MaxStep', 1e-3);
[tf, yf] = ode45(@(t, y) flapODE(t, y, op), [0 0.5], [0; 0], opts);
t90 = interp1(yf(:,1), tf, pi/2); t_open = tf(end);
op0 = op; op0.q = 0;  % ground (bench) case, no airflow
[tg0, yg0] = ode45(@(t, y) flapODE(t, y, op0), [0 0.5], [0; 0], odeset('Events', @(t, y) stopEvent(t, y, op0), 'MaxStep', 1e-3));
t90g = interp1(yg0(:,1), tg0, pi/2);
R.door = struct('t_to_90deg_s', round(t90, 3), 't_to_stop_s', round(t_open, 3), 'stop_deg', th_open, ...
    'command_to_open_s', round(t_rx + t_servo + t_open, 3), 'distance_at_14ms_m', round(V_cr * (t_rx + t_servo + t_open), 2), ...
    'bench_t_to_90deg_s', round(t90g, 3), 'bench_t_to_stop_s', round(tg0(end), 3), ...
    'bench_note', 'without airflow the flap swings to the stop, then settles hanging at about 90 deg', 'flap_stop_load_N', round(F_open, 3));

%% ---------------- CG during the release, free surface, slosh ----------------
tr = I.aero.trim; sel = find(strcmp({tr.site}, 'Chennai (venue)') & abs([tr.mass_g] - I.mass.loaded_g) < 5 & [tr.V] == V_cr, 1);
th_trim = tr(sel).alpha;    % pod pitch in loaded level cruise (AVL alpha is the pod alpha)
CL_trim = tr(sel).CL;
me = I.mass.empty_g; xe = I.mass.cg_empty_x;
ze = MI.check_p2_cg.z_cg;
Tt = geomTable(G, th_trim);
dc = drain(Tt, P, th_trim, 1.0, Cd_lo, A_v_design, p_crack_nom, true, I.bottle.water_ml);
mw = dc.V * rho_w * 1e-6;
xw = interp1(Tt.V, Tt.xc, dc.V); zw = interp1(Tt.V, Tt.zc, dc.V);
xcg = (me * xe + mw .* xw) ./ (me + mw);
SM = (I.aero.x_np - xcg) / I.aero.chord * 100;
% quasi-static free-surface effect: water centroid shift per radian of tilt of the apparent gravity
dth = 0.5;
Tp = geomTable(G, th_trim + dth); Tm = geomTable(G, th_trim - dth);
dxdth = zeros(size(dc.V));
for i = 1:numel(dc.V)
    v = dc.V(i);
    if v < 1e3, dxdth(i) = 0; continue; end
    dxdth(i) = (interp1(Tp.V, Tp.xc, v) - interp1(Tm.V, Tm.xc, v)) / deg2rad(2*dth);   % mm/rad
end
dSM = CL_trim / I.aero.CLa * (mw ./ (me + mw)) .* dxdth / I.aero.chord * 100;   % % MAC, dtheta_f/dalpha = 1 (est.)
SMe = SM - dSM;
R.cg_release = struct('pitch_deg', round(th_trim, 2), 'x_full_water_centroid', round(xw(1), 2), ...
    'z_full_water_centroid', round(zw(1), 2), 'x_cg_start', round(xcg(1), 2), 'x_cg_end', round(xcg(end), 2), ...
    'x_cg_min', round(min(xcg), 2), 'x_cg_max', round(max(xcg), 2), 'cg_travel_mm', round(max(xcg) - min(xcg), 2), ...
    'SM_start_pct', round(SM(1), 2), 'SM_end_pct', round(SM(end), 2), 'SM_min_pct', round(min(SM), 2), ...
    'free_surface_dSM_max_pct', round(max(dSM), 2), 'SM_eff_min_pct', round(min(SMe), 2), 'CL_used', round(CL_trim, 3));
R.cg_release.note = 'water centroid from the bottle geometry; KEY_NUMBERS uses X 80 for the full bottle';

% slosh frequencies vs fill (n = 1, level)
fills = linspace(0.03, 0.97, 60) * R.bottle.inner_volume_ml * 1000;
fl = zeros(size(fills)); ft = fl;
for i = 1:numel(fills)
    zz = interp1(T0.V, T0.zeta, fills(i));
    Lfs = interp1(T0.zeta, T0.Lfs, zz) / 1000; Afs = interp1(T0.zeta, T0.Afs, zz) / 1e6;
    heq = fills(i) * 1e-9 / Afs;
    fl(i) = sqrt(g * pi / Lfs * tanh(pi * heq / Lfs)) / (2*pi);
    W = interp1(T0.zeta, T0.Wmid, zz) / 1000; dmid = zz - Zax;
    Acr = segA(dmid, R_in_cyl) * 1e-6; heq2 = Acr / W;
    ft(i) = sqrt(g * pi / W * tanh(pi * heq2 / W)) / (2*pi);
end
mfill = fills * rho_w * 1e-6;
R.slosh = struct('water_g', round(mfill, 1), 'f_long_Hz', round(fl, 3), 'f_trans_Hz', round(ft, 3), ...
    'f_long_range_Hz', round([min(fl) max(fl)], 2), 'f_long_half_Hz', round(interp1(mfill, fl, 500), 2), ...
    'f_trans_half_Hz', round(interp1(mfill, ft, 500), 2));

% aircraft longitudinal modes (AVL derivatives, inertia from the mass items)
it = MI.items; m_i = [it.m]' / 1000; x_i = [it.x]' / 1000; z_i = [it.z]' / 1000;
dx_i = [it.dx]' / 1000; dz_i = [it.dz]' / 1000;
modes = struct([]);
for c = 1:2
    if c == 1, mw_c = I.mass.water_g / 1000; V = V_cr; lab = 'loaded'; LD = I.aero.cruise_loaded.LD;
    else, mw_c = 0; V = I.aero.cruise_empty.V; lab = 'empty'; LD = I.aero.cruise_empty.LD; end
    mtot = sum(m_i) + mw_c;
    xc = (sum(m_i .* x_i) + mw_c * xw(1)/1000) / mtot; zc = (sum(m_i .* z_i) + mw_c * zw(1)/1000) / mtot;
    Iyy = sum(m_i .* ((x_i - xc).^2 + (z_i - zc).^2) + m_i .* (dx_i.^2 + dz_i.^2) / 12);
    Lb = I.bottle.length / 1000; Rb = R_in_cyl / 1000;
    Iyy = Iyy + mw_c * ((3*Rb^2 + Lb^2)/12 + (xw(1)/1000 - xc)^2 + (zw(1)/1000 - zc)^2);   % water frozen (upper bound)
    q = 0.5 * rho_a * V^2; Sw = I.aero.S; cw = I.aero.chord / 1000;
    Za = -q * Sw / (mtot * V) * I.aero.CLa;              % 1/s
    Ma = q * Sw * cw * I.aero.Cma / Iyy;                  % 1/s2
    Mq = q * Sw * cw^2 * I.aero.Cmq / (2 * V * Iyy);      % 1/s
    Cmad = I.aero.Cmq * 0.45;                             % Cm_alphadot = Cmq(tail) x deps/dalpha 0.45 (est.)
    Mad = q * Sw * cw^2 * Cmad / (2 * V * Iyy);
    wsp = sqrt(Za * Mq - Ma); zsp = -(Mq + Mad + Za) / (2 * wsp);
    wph = sqrt(2) * g / V; zph = 1 / (sqrt(2) * LD);
    modes(c).case = lab; modes(c).mass_kg = round(mtot, 4); modes(c).Iyy_kgm2 = round(Iyy, 4); modes(c).V = V;
    modes(c).f_sp_Hz = round(wsp/(2*pi), 2); modes(c).zeta_sp = round(zsp, 2);
    modes(c).f_ph_Hz = round(wph/(2*pi), 3); modes(c).zeta_ph = round(zph, 3);
end
R.modes = modes;     % hand estimate (short-period approximation, Lanchester phugoid)
% AVL eigenmodes (analysis/aero/stability.json, avl_stability.py) when present: used for the bands in the figure
fs = fullfile(repo, 'analysis', 'aero', 'stability.json');
if exist(fs, 'file')
    ST = jsondecode(fileread(fs)); cs = {'loaded', 'empty'};
    for c = 1:2
        md = ST.cases.(cs{c}).modes;
        R.modes_avl(c) = struct('case', cs{c}, 'f_sp_Hz', round(md.short_period.wn/(2*pi), 2), 'zeta_sp', round(md.short_period.zeta, 2), ...
            'f_ph_Hz', round(md.phugoid.wn/(2*pi), 3), 'zeta_ph', round(md.phugoid.zeta, 3), ...
            'f_dutch_roll_Hz', round(md.dutch_roll.wn/(2*pi), 2), 'roll_tau_s', round(md.roll.tau_s, 3));
    end
    spb = [min([R.modes_avl.f_sp_Hz]) max([R.modes_avl.f_sp_Hz])]; phb = [min([R.modes_avl.f_ph_Hz]) max([R.modes_avl.f_ph_Hz])];
    R.modes_source = 'AVL eigenmodes (analysis/aero/stability.json); hand estimate in R.modes';
else
    spb = [min([modes.f_sp_Hz]) max([modes.f_sp_Hz])]; phb = [min([modes.f_ph_Hz]) max([modes.f_ph_Hz])];
    R.modes_source = 'hand estimate (short-period approximation, Lanchester phugoid)';
end
R.slosh.sp_band_Hz = spb; R.slosh.ph_band_Hz = phb;
R.slosh.baffles = 'not needed (see README): sealed bottle, drain about 18 s, short period well damped, phugoid far below the slosh band';

%% ---------------- figures ----------------
% 1. water mass against time
f = newFig(S, S.W_FULL, 2.8); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
show = [1 2 3 4 7 13 14]; labs = {};
ci = 1;
for i = show
    ks = unique([1:25:numel(D(i).t), numel(D(i).t)]);
    plot(ax, D(i).t(ks), D(i).V(ks) * rho_w * 1e-6, 'Color', S.C(ci,:), 'LineWidth', S.LW); labs{end+1} = D(i).name; ci = ci + 1; %#ok<SAGROW>
end
xline(ax, 15, '--', 'D-045 limit 15 s', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'LabelVerticalAlignment', 'top', 'HandleVisibility', 'off');
yline(ax, 10, '--', '10 g residual limit', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'LabelHorizontalAlignment', 'right', 'HandleVisibility', 'off');
xlim(ax, [0 40]); ylim(ax, [0 1050]);
xlabel(ax, 'Time after the door opens (s)'); ylabel(ax, 'Water in the bottle (g)');
legend(ax, labs, 'Box', 'off', 'FontSize', 7, 'Location', 'northeast');
saveFig(f, fullfile(figdir, 'release_drain_mass_time'));

% 2. residual against pitch
f = newFig(S, S.W_HALF*1.6, 2.6); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
patch(ax, [0 3 3 0], [0 0 60 60], S.GRID, 'EdgeColor', 'none', 'FaceAlpha', 0.8, 'HandleVisibility', 'off');
text(ax, 1.5, 55, 'release band 0-3°', 'HorizontalAlignment', 'center', 'FontSize', 7, 'Color', S.INK2);
plot(ax, th_sweep, res_sweep, 'Color', S.C(1,:), 'LineWidth', S.LW);
plot(ax, th_sweep, res_sweep + film_g, 'Color', S.C(2,:), 'LineWidth', S.LW);
yline(ax, 10, '--', 'D-045: < 10 g', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'LabelHorizontalAlignment', 'left', 'HandleVisibility', 'off');
xlabel(ax, 'Pod pitch (deg, nose up +)'); ylabel(ax, 'Water left after the drain (g)');
legend(ax, {'puddle below the bore lip', sprintf('puddle + wall film (est. %.0f g)', film_g)}, 'Box', 'off', 'FontSize', 7, 'Location', 'north');
ylim(ax, [0 60]); xlim(ax, [-6 10]);
saveFig(f, fullfile(figdir, 'release_residual_pitch'));

% 3. vent check
f = newFig(S, S.W_HALF*1.6, 2.6); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
for b = 1:numel(pc_sweep)
    plot(ax, Av_sweep, tv(b,:), '-o', 'Color', S.C(b,:), 'LineWidth', S.LW, 'MarkerSize', 3, 'MarkerFaceColor', S.C(b,:));
end
xline(ax, A_v_design, '--', sprintf('design %.1f mm²', A_v_design), 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
yline(ax, 15, '--', '15 s', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
xlabel(ax, 'Vent flow area (mm²)'); ylabel(ax, 'Drain time, n 1, 0°, Cd 0.6 (s)');
legend(ax, arrayfun(@(p) sprintf('opening %d Pa', p), pc_sweep, 'UniformOutput', false), 'Box', 'off', 'FontSize', 7);
ylim(ax, [10 max(30, ceil(max(tv(:))))]);
saveFig(f, fullfile(figdir, 'release_vent_check'));

% 4. margins bar chart
mg = {
 'Servo pull, start (nominal preload, μ 0.4)', R.servo.margin_start_nom
 'Servo pull, start (worst preload, μ 0.5)',   R.servo.margin_start_worst
 'Servo pull, worst, torque derated 50 %',     R.servo.margin_derated50_worst
 'Servo pull, mid-travel (μk 0.3)',            R.servo.margin_travel_kinetic
 'Pin travel (12.7 / needed)',                 R.servo.travel_margin
 'Seal at 10 g, design 0.4 mm squeeze',               R.forces.seal_margin_10g
 'Seal at 10 g × 1.5, design squeeze',                 R.forces.seal_margin_10g_ult
 'Seal at 10 g, min. preload (0.2 mm, soft foam)', R.forces.seal_margin_10g_minpreload
 'Safety pin shear (15 g)',                    R.safety_pin.pin_margin
 'Latch tab bearing (15 g)',                   R.safety_pin.tab_bearing_margin
 'Latch tab shear-out (15 g)',                 R.safety_pin.tab_shearout_margin
 'Drain to residual + 2 g (15 s / worst)',     15 / R.drain.worst_t_s
 'Drain 95 % out (15 s / worst)',              15 / R.drain.worst_t95_s
 'Residual at 0-3° (10 g / max)',              10 / R.residual.max_0_3deg_with_film_g
 'Vent area (design / 5 % loss area)',         A_v_design / R.vent.area_for_5pct_loss_mm2 };
vals = cell2mat(mg(:,2)); n = numel(vals); cap = 5;
f = newFig(S, S.W_FULL, 4.0); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
for i = 1:n
    col = S.C(1,:); if vals(i) < 1, col = S.BAD; end
    barh(ax, n+1-i, min(vals(i), cap), 0.65, 'FaceColor', col, 'EdgeColor', 'none');
    lbl = sprintf('%.2f', vals(i)); if vals(i) >= 10, lbl = sprintf('%.0f', vals(i)); end
    if vals(i) < 1, lbl = [lbl '  fails']; end
    xt = min(vals(i), cap) + 0.06; if vals(i) < 1.15 && vals(i) > 0.8, xt = 1.08; end
    text(ax, xt, n+1-i, lbl, 'FontSize', 7, 'Color', S.INK, 'VerticalAlignment', 'middle');
end
xline(ax, 1, '--', 'Color', S.INK2, 'LineWidth', 0.9);
text(ax, 1.03, n + 0.85, 'required 1.0', 'FontSize', 7, 'Color', S.INK2, 'VerticalAlignment', 'middle');
set(ax, 'YTick', 1:n, 'YTickLabel', flipud(mg(:,1)), 'YGrid', 'off'); xlim(ax, [0 cap + 0.8]); ylim(ax, [0.4 n + 1.2]);
xlabel(ax, sprintf('Margin = capability / demand (bars cut at %d)', cap));
saveFig(f, fullfile(figdir, 'release_margins'));

% 5. CG and static margin during the release
f = newFig(S, S.W_HALF*1.6, 2.6); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
ks = unique([1:25:numel(dc.t), numel(dc.t)]);
plot(ax, dc.t(ks), SM(ks), 'Color', S.C(1,:), 'LineWidth', S.LW);
plot(ax, dc.t(ks), SMe(ks), 'Color', S.C(2,:), 'LineWidth', S.LW);
yline(ax, 7, '--', 'R21: 7 %', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
yline(ax, 5, '--', '5 %', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
yline(ax, 15, '--', '15 %', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
xlabel(ax, 'Time after the door opens (s)'); ylabel(ax, 'Static margin (% MAC)');
legend(ax, {'rigid water (CG shift only)', 'with the free-surface shift (quasi-static, est.)'}, 'Box', 'off', 'FontSize', 7, 'Location', 'south');
ylim(ax, [0 18]); xlim(ax, [0 ceil(dc.t_drain) + 2]);
saveFig(f, fullfile(figdir, 'release_static_margin'));

f = newFig(S, S.W_HALF*1.6, 2.6); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
ks = unique([1:25:numel(dc.t), numel(dc.t)]);
plot(ax, dc.t(ks), xcg(ks), 'Color', S.C(1,:), 'LineWidth', S.LW);
plot(ax, dc.t(ks), xw(ks), 'Color', S.C(2,:), 'LineWidth', S.LW);
xlabel(ax, 'Time after the door opens (s)'); ylabel(ax, 'X from the wing LE (mm)');
legend(ax, {'aircraft CG', 'water centroid'}, 'Box', 'off', 'FontSize', 7, 'Location', 'best');
xlim(ax, [0 ceil(dc.t_drain) + 2]);
saveFig(f, fullfile(figdir, 'release_cg_time'));

% 6. slosh frequencies against the aircraft modes
f = newFig(S, S.W_HALF*1.6, 2.6); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
patch(ax, [0 1000 1000 0], [spb(1) spb(1) spb(2) spb(2)], S.GRID, 'EdgeColor', 'none', 'HandleVisibility', 'off');
patch(ax, [0 1000 1000 0], [phb(1) phb(1) phb(2) phb(2)], S.GRID, 'EdgeColor', 'none', 'HandleVisibility', 'off');
text(ax, 20, mean(spb), sprintf('short period %.1f-%.1f Hz', spb), 'FontSize', 7, 'Color', S.INK2, 'VerticalAlignment', 'middle');
text(ax, 20, phb(2) + 0.08, sprintf('phugoid %.2f-%.2f Hz', phb), 'FontSize', 7, 'Color', S.INK2, 'VerticalAlignment', 'bottom');
plot(ax, mfill, fl, 'Color', S.C(1,:), 'LineWidth', S.LW);
plot(ax, mfill, ft, 'Color', S.C(2,:), 'LineWidth', S.LW);
xlabel(ax, 'Water in the bottle (g)'); ylabel(ax, 'Frequency (Hz)');
legend(ax, {'1st slosh mode, along X (pitch)', '1st slosh mode, across Y (roll)'}, 'Box', 'off', 'FontSize', 7, 'Location', 'northwest');
xlim(ax, [0 1000]); ylim(ax, [0 4.5]);
saveFig(f, fullfile(figdir, 'release_slosh_modes'));

% 7. door opening
f = newFig(S, S.W_HALF*1.6, 2.4); ax = axes(f); S.applyAxes(ax); hold(ax, 'on');
plot(ax, tf * 1000, rad2deg(yf(:,1)), 'Color', S.C(1,:), 'LineWidth', S.LW);
plot(ax, tg0 * 1000, rad2deg(yg0(:,1)), 'Color', S.C(2,:), 'LineWidth', S.LW);
yline(ax, th_open, '--', 'flap stop 157° (D-061)', 'Color', S.INK2, 'LineWidth', 0.9, 'FontSize', 7, 'HandleVisibility', 'off');
xlabel(ax, 'Time after the pin clears the tab (ms)'); ylabel(ax, 'Door angle (deg)');
legend(ax, {'in flight, 14 m/s', 'on the bench, no airflow'}, 'Box', 'off', 'FontSize', 7, 'Location', 'southeast');
xlim(ax, [0 200]); ylim(ax, [0 170]);
saveFig(f, fullfile(figdir, 'release_door_opening'));

%% ---------------- write results ----------------
R.inputs = struct('rho_w', rho_w, 'rho_a', rho_a, 'V_cruise', V_cr, 'Cd_range', [Cd_lo Cd_hi], 'Cd_v_est', Cd_v, ...
    'p_crack_nom_Pa_est', p_crack_nom, 'film_gpm2_est', film_gpm2, 'film_range_gpm2_est', film_range, ...
    'C_wallis', C_wallis, 'C_weir_est', C_weir, 'E_petg_est', E_petg, 'E_foam_Pa', E_foam, 'squeeze_mm_est', delta*1000, ...
    'mu_static', mu_s, 'mu_kinetic', mu_k, 'Cp_cavity_est', Cp_cav, 'kick_spring_Nm_est', M_spring0, ...
    'petg_tensile_shear_bearing_MPa_est', [petg_t petg_s petg_b]/1e6, 'steel_pin_shear_MPa_est', tau_steel/1e6, ...
    'deps_dalpha_est', 0.45, 'trim_pitch_deg', th_trim);
fid = fopen(fullfile(here, 'results.json'), 'w'); fwrite(fid, jsonencode(R, 'PrettyPrint', true)); fclose(fid);

% Sampled model outputs for the vector figures in the abstract.
figure_data = struct();
for i = 1:numel(D)
    ks = unique([1:25:numel(D(i).t), numel(D(i).t)]);
    figure_data.drain(i) = struct('name', D(i).name, 'trace', [D(i).t(ks)', D(i).V(ks)' * rho_w * 1e-6]);
end
ks = unique([1:25:numel(dc.t), numel(dc.t)]);
figure_data.cg = [dc.t(ks)', xcg(ks)', xw(ks)'];  % time, aircraft CG, water centroid
fid = fopen(fullfile(here, 'figure_data.json'), 'w'); fwrite(fid, jsonencode(figure_data)); fclose(fid);

fprintf('drain nominal %.2f s, worst %.2f s (%s); residual 0/3/5 deg %.1f/%.1f/%.1f g + film %.1f g\n', ...
    R.drain.nominal_t_s, R.drain.worst_t_s, R.drain.worst_case, R.residual.at.p0, R.residual.at.p3, R.residual.at.p5, film_g);
fprintf('inner volume %.0f mL, ullage %.0f mL; full centroid X %.1f\n', R.bottle.inner_volume_ml, R.bottle.ullage_ml, xw(1));
fprintf('servo margins: start nom %.2f worst %.2f derated %.2f travel %.2f\n', R.servo.margin_start_nom, R.servo.margin_start_worst, R.servo.margin_derated50_worst, R.servo.margin_travel_kinetic);
fprintf('preload nom %.2f N (%.2f-%.2f), 10 g door force %.2f N, p10 %.2f kPa\n', Fg_nom, Fg_min, Fg_max, Fp10, R.forces.hydro(3).pressure_kPa);
fprintf('CG %.2f -> %.2f (min %.2f max %.2f); SM min %.2f, SMeff min %.2f\n', xcg(1), xcg(end), min(xcg), max(xcg), min(SM), min(SMe));
fprintf('slosh long %.2f-%.2f Hz (half %.2f), trans half %.2f; sp %.2f/%.2f Hz, ph %.3f/%.3f Hz\n', min(fl), max(fl), R.slosh.f_long_half_Hz, R.slosh.f_trans_half_Hz, modes(1).f_sp_Hz, modes(2).f_sp_Hz, modes(1).f_ph_Hz, modes(2).f_ph_Hz);
fprintf('door open %.3f s, command to open %.3f s; vent no-vent %.1f s, 5%% area %.1f mm2\n', t_open, R.door.command_to_open_s, R.vent.no_vent_t_s, R.vent.area_for_5pct_loss_mm2);

%% ======================= local functions =======================
function A = segA(d, r)
% area of a circle of radius r below a chord at height d from its centre (vectorised)
d = max(min(d, r), -r);
A = r.^2 .* acos(-d ./ max(r, eps)) + d .* sqrt(max(r.^2 - d.^2, 0));
A(r <= 0) = 0;
end

function M = segM(d, r)
% first moment (about the centre, vertical) of the segment below the chord: -2/3 (r^2 - d^2)^(3/2)
d = max(min(d, r), -r);
M = -2/3 * (max(r.^2 - d.^2, 0)).^1.5;
M(r <= 0) = 0;
end

function T = geomTable(G, th)
% volume, centroid and free-surface data against the level zeta (height along the apparent 'up', mm)
c = cosd(th); s = sind(th);
Hlow = (G.Zax - G.r) * c - G.X * s; Hhigh = (G.Zax + G.r) * c - G.X * s;
zeta = linspace(min(Hlow) - 0.01, max(Hhigh) + 0.01, 1800);
dl = (zeta + G.X * s) / c - G.Zax;          % slices x levels: level above the axis in each slice
A = segA(dl, G.r) - segA(dl, G.rp);
Mz = segM(dl, G.r) - segM(dl, G.rp);
w = 2 * sqrt(max(G.r.^2 - dl.^2, 0)) - 2 * sqrt(max(G.rp.^2 - dl.^2, 0));
T.zeta = zeta(:);
T.V = (sum(A, 1) * G.du)';
T.xc = (sum(A .* G.X, 1) ./ max(sum(A, 1), eps))';
T.zc = (G.Zax + sum(Mz, 1) ./ max(sum(A, 1), eps))';
T.Afs = (sum(w, 1) * G.du)';
has = w > 1e-6;
Lfs = zeros(numel(zeta), 1);
for j = 1:numel(zeta)
    k = find(has(:, j)); if ~isempty(k), Lfs(j) = G.u(k(end)) - G.u(k(1)) + G.du; end
end
T.Lfs = Lfs;
[~, im] = min(abs(G.u - 90)); T.Wmid = w(im, :)';
[T.V, iu] = unique(T.V); T.zeta = T.zeta(iu); T.xc = T.xc(iu); T.zc = T.zc(iu); T.Afs = T.Afs(iu); T.Lfs = T.Lfs(iu); T.Wmid = T.Wmid(iu);
end

function [Hlip, Hexit] = lipExit(P, th)
c = cosd(th); s = sind(th);
xl = P.x_o + 7 * sign(th);                  % lowest point of the bore entry rim (aft edge when nose up)
Hlip = P.lip_z * c - xl * s;
Hexit = P.exit_z * c - P.x_o * s;
end

function out = drain(T, P, th, n, Cd, Av, pc, vented, V0ml)
% explicit integration of dV/dt = -Q; Q = min(orifice with vent loss (or glug), weir at the bore entry)
[Hlip, Hexit] = lipExit(P, th);
Vres = interp1(T.zeta, T.V, Hlip);
gn = n * P.g; dt = 0.002; tmax = 200;
V = V0ml * 1000; t = 0; tt = zeros(1, 1e5); VV = tt; k = 1; tt(1) = 0; VV(1) = V;
CdA = Cd * P.A_o;
if isinf(Av), kv = 0; elseif Av > 0, kv = 0.5 * P.rho_a / (P.Cd_v * Av * 1e-6)^2; else, kv = Inf; end
jg = (P.C_wallis / (1 + sqrt(P.rho_a / P.rho_w)))^2 * sqrt(gn * P.D_o);   % flooding (glug) flux, m/s
Qg = jg * P.A_o;
Lw = pi * P.D_o;
while t < tmax
    z = interp1(T.V, T.zeta, V);
    he = max(z - Hexit, 0) / 1000; hl = max(z - Hlip, 0) / 1000;
    Qv = 0;
    if vented && gn * he * P.rho_w > pc && ~isinf(kv)
        Qv = CdA * sqrt(2 * (gn * he - pc / P.rho_w) / (1 + 2 * CdA^2 * kv / P.rho_w));
    end
    Qo = max(Qv, min(Qg, CdA * sqrt(2 * gn * he)));
    Qw = P.C_weir * 2/3 * sqrt(2 * gn) * Lw * hl^1.5;
    Q = min(Qo, Qw) * 1e9;                 % mm3/s
    if V - Vres < 50 || Q < 1, break; end
    V = max(V - Q * dt, Vres); t = t + dt; k = k + 1; tt(k) = t; VV(k) = V;
end
tt = tt(1:k); VV = VV(1:k);
out.t = tt; out.V = VV; out.res_g = Vres * P.rho_w * 1e-6;
i2 = find(VV - Vres <= 2000 / (P.rho_w / 1000), 1); if isempty(i2), i2 = k; end
out.t_drain = tt(i2);
i95 = find(V0ml*1000 - VV >= 0.95 * (V0ml*1000 - Vres), 1); if isempty(i95), i95 = k; end
out.t95 = tt(i95);
end

function [EI, Ix] = flapEI(E, b, skin, t, rw, pitch)
% skin (b x skin) with ribs (rw x (t - skin)) at 'pitch' on its lower face; returns EI (N m2)
nr = max(floor(b / pitch), 1); hr = t - skin;
A1 = b * skin; y1 = skin / 2; A2 = nr * rw * hr; y2 = skin + hr / 2;
yc = (A1 * y1 + A2 * y2) / (A1 + A2);
Ix = b * skin^3 / 12 + A1 * (y1 - yc)^2 + nr * rw * hr^3 / 12 + A2 * (y2 - yc)^2;
EI = E * Ix;
end

function dy = flapODE(~, y, o)
th = y(1); w = y(2);
gap = o.b * max(sin(th), 0);
Mw = o.F0 * o.b * max(1 - gap / o.gap_full, 0) + o.Fj * o.b * max(cos(th), 0)^2;    % pressure, then jet (est.)
Mg = o.m * o.g * o.rc * cos(th);                                                   % opening below 90 deg
Ms = o.M_s * max(1 - th / (pi/2), 0);                                              % kick spring (est.)
Ma = 0;
if o.q > 0 && sin(th) > o.recess / o.Lf
    e = o.Lf - o.recess / sin(th);                                                 % length below the belly line
    beta = pi - th; if th < pi/2, beta = th; end
    Fn = o.q * 1.17 * abs(sin(beta)) * e * o.w;
    Ma = Fn * (o.Lf - e/2);                                                        % aft-going air pushes it open
end
c_air = 2e-5;                                                                      % (est.) damping N m s
dy = [w; (Mw + Mg + Ms + Ma - c_air * w) / o.Ih];
end

function [v, term, dir] = stopEvent(~, y, o)
v = y(1) - o.th_stop; term = 1; dir = 1;
end

function f = newFig(S, w, h)
f = figure('Units', 'inches', 'Position', [1 1 w h], 'Color', 'w', 'Visible', 'off');
set(f, 'DefaultAxesFontName', S.FONT, 'DefaultTextFontName', S.FONT);
end

function saveFig(f, base)
exportgraphics(f, [base '.png'], 'Resolution', 300);
exportgraphics(f, [base '.pdf'], 'ContentType', 'vector');
close(f);
end
