%DRAG_BUILDUP Parasite drag of the parts AVL does not give drag for (pod, booms, tail block, nose, protuberances).
%   Run: run_matlab_file analysis/performance/drag_buildup.m   (reads analysis/aero/geometry.json from
%   analysis/aero/avl_stability.py; writes drag_buildup.json here). The wing, stabiliser and fin profile drag is
%   already in AVL (CDCL polars in revB.avl), so it is not counted again.
%   Method: component build-up, Raymer, Aircraft Design: A Conceptual Approach, 6th ed., sec. 12.5:
%   CD0_c = Cf * FF * Q * Swet / Sref, Cf turbulent flat plate (Eq. 12.27, M ~ 0), body form factor
%   FF = 1 + 60/f^3 + f/400 (Eq. 12.31). The pod runs in the tractor propeller's slipstream, so it is taken fully
%   turbulent (est.). Values marked (est.) are engineering estimates, not from a source.
here = fileparts(mfilename('fullpath'));
repo = fileparts(fileparts(here));
G = jsondecode(fileread(fullfile(repo, 'analysis', 'aero', 'geometry.json')));
K = jsondecode(fileread(fullfile(repo, 'aircraft', 'key_numbers.json')));
Sref = K.dimensions.wing_area_m2;
V = K.aero.cruise_loaded.V;            % reference speed (cruise) for the Reynolds numbers
rho = 1.15;                            % venue
mu = 1.87e-5;                          % air at 32 degC (Sutherland), Pa s
nu = mu / rho;
Cf = @(L) 0.455 ./ (log10(V * L / nu)).^2.58;     % Raymer Eq. 12.27 (turbulent, M -> 0)

% ---- pod (flat-panel box) ----
st = G.pod.stations;
x = [st.x] / 1e3; hw = [st.half_width] / 1e3; zt = [st.z_top] / 1e3; zb = [st.z_bottom] / 1e3;
h = zt - zb; w = 2 * hw; under = [st.top_under_wing];
perim = 2 * h + w + w .* ~under;                  % two sides + bottom + top (where not under the wing)
SwetPod = trapz(x, perim);
Lpod = x(end) - x(1);
Amax = max(w .* h);
deq = sqrt(4 * Amax / pi);
f = Lpod / deq;
FFpod = 1 + 60 / f^3 + f / 400;
Qpod = 1.1;                                        % box section with sharp longerons, high wing on top (est.)
CDpod = Cf(Lpod) * FFpod * Qpod * SwetPod / Sref;
Abase = w(end) * h(end);                           % flat aft face where the booms leave the pod
CDbase = 0.12 * Abase / Sref;                      % base pressure coefficient 0.12 on the base area (est.)
Anose = w(1) * h(1);                               % flat nose face behind the motor (nose ring)
CDnose = 0.15 * Anose / Sref;                      % blunt face partly shielded by the motor can (est.)

% ---- booms (2 x carbon tube, exposed from the pod end to the tail block) ----
bb = G.boom.bb / 1e3; d = G.boom.outer_diameter / 1e3;
Lb = G.tail_block.bb(1) / 1e3 - x(end);
SwetB = 2 * pi * d * Lb;
FFb = 1 + 60 / (Lb / d)^3 + (Lb / d) / 400;
CDboom = Cf(Lb) * FFb * 1.0 * SwetB / Sref;

% ---- tail block and collars (PETG node under the fin) ----
tb = G.tail_block.bb / 1e3;
Atb = (tb(4) - tb(3)) * (tb(6) - tb(5));
CDtb = 0.6 * Atb / Sref;                           % bluff block, frontal area (est.)

comp = [CDpod; CDbase; CDnose; CDboom; CDtb];
misc = 0.10 * sum(comp);       % leakage and protuberances: horns, servo arms, pushrod exits, hinge gaps, bands (est.)
dCD0 = sum(comp) + misc;
names = {'pod skin friction + form'; 'pod base (aft face)'; 'pod nose face'; 'booms (2)'; 'tail block'; ...
         'leakage and protuberances (10 %)'};
vals = [comp; misc];
fprintf('Pod: Swet %.4f m2, L %.3f m, d_eq %.3f m, f %.2f, FF %.3f, Cf %.5f\n', SwetPod, Lpod, deq, f, FFpod, Cf(Lpod));
fprintf('Booms: exposed %.3f m each, Swet %.4f m2, FF %.3f\n', Lb, SwetB, FFb);
for i = 1:numel(names)
    fprintf('  %-36s dCD0 %.5f\n', names{i}, vals(i));
end
fprintf('Parasite drag not in AVL: dCD0 = %.5f (Sref %.4f m2)\n', dCD0, Sref);
out.generated_by = 'analysis/performance/drag_buildup.m';
out.method = 'Raymer 6th ed. sec. 12.5 component build-up; turbulent Cf (Eq. 12.27), body FF (Eq. 12.31)';
out.V_ref = V; out.rho = rho; out.nu = nu; out.Sref = Sref;
out.pod = struct('Swet_m2', SwetPod, 'L_m', Lpod, 'd_eq_m', deq, 'fineness', f, 'FF', FFpod, 'Q', Qpod, ...
                 'Cf', Cf(Lpod), 'A_base_m2', Abase, 'A_nose_m2', Anose);
out.booms = struct('L_exposed_m', Lb, 'd_m', d, 'Swet_m2', SwetB, 'FF', FFb, 'Cf', Cf(Lb));
out.components = cell2struct(num2cell(vals), matlab.lang.makeValidName(names), 1);
out.component_names = names;
out.component_values = vals;
out.dCD0_parasite = dCD0;
fid = fopen(fullfile(here, 'drag_buildup.json'), 'w');
fprintf(fid, '%s', jsonencode(out, 'PrettyPrint', true));
fclose(fid);
