"""Reproducible plots, input analyses and interpretations."""
# Short name, analysis, builder and arguments, heading, interpretation.
ROWS = [
('timeline','fit','timeline oral/events.json --subject P01','The dosing and sampling record','Read the dose and six collections in order. The symbols identify records. A long gap here says nothing about the concentration between samples.'),
('observations','fit','observations oral/events.json --diagnostics run --subject P01','One participant, two predictions','Compare the six measurements with predictions at the same times. Both lines join fitted values at records. Neither line locates a peak between visits.'),
('goodness-of-fit','fit','goodness-of-fit run --against pred','A scatter plot at zero random effects','Each point in the scatter plot compares a measurement with the mean at zero random effects. The vertical clusters arise because participants share a dose and a schedule. Try --against ipred to condition on the individual estimates.'),
('residuals','fit','residuals run --kind cwres --against time','Residuals across visits','Compare the center and spread of conditional weighted residuals at each visit. A shift at the last time can be difficult to see in the pooled histogram.'),
('residual-histogram','fit','residual-histogram run --kind cwres','The pooled residual distribution','Bar area represents relative frequency. Compare the tails with the reference density. The ordering of observations within participants disappears in this view.'),
('residual-qq','fit','residual-qq run --kind cwres','Residual quantiles','Read the vertical departures at both ends of the reference line. The extreme points depend on very few observations.'),
('random-effects','fit','random-effects run','Individual estimates and the population distribution','The individual estimates of the clearance effect borrow information from the population. A narrower spread of the estimates can result from this conditioning.'),
('shrinkage','fit','shrinkage run','Shrinkage by effect','Compare the SD of the individual estimates with the fitted population SD. This study has one random effect. The note reports residual shrinkage separately.'),
('trace','fit','trace run','Progress during optimization','Locate an iteration on both panels. A small change in objective can coincide with a substantial gradient. Read the stopping rule in the fit report.'),
('posterior-trace','draws','posterior-trace sample.json --coordinate CL --transform natural','Clearance draws by chain','Follow the retained draws of typical clearance on the natural scale. The short run fails the checks for mixing and effective sample size. The draws are unqualified.'),
('forest','fit','forest run --level 0.95','Parameter intervals','Each row names an estimate and a Wald interval. Compare an interval with the estimate in the same units. Widths across parameters can reflect differences in scale.'),
('correlation','fit','correlation run','Pairs of estimates','The ranking draws attention to estimates that move together. These are correlations in parameter uncertainty. Correlations between participant characteristics answer another question.'),
('spectrum','fit','spectrum run','Information across directions','Read the operator and chart on the figure before comparing eigenvalues. A small eigenvalue identifies a weak combination of coordinates. The eigenvector identifies the combination.'),
('comparison','project','comparison --project lesson/trial choices','Fits of the same study','The project compares starting values and a deliberately short run. Inspect the candidate states in the comparison before interpreting apparent agreement.'),
('simulation','simulation','simulation sim.json --replicate 0','One replicate','The simulated measurements in replicate zero include residual variation. Repeating the study changes the cloud even at the same dose.'),
('trajectories','simulation','trajectories sim.json --limit 24','Following individual predictions','Each line follows one simulated profile. The limit selects the first profiles in replicate order. It gives a legible sample without defining a population interval.'),
('envelope','simulation','envelope sim.json --minimum 10','Central range of simulated observations','The ribbon runs from the fifth to the 95th percentile of pooled simulated observations at each visit. A person can cross both edges over the course of a study.'),
('ridgeline','simulation','ridgeline --source oral=sim.json --design-records --unit mg/L --time-unit h --points 64','Distributions across visits','Read across a ridge for the spread at one time. The time axis separates density estimates. Changing the overlap changes how much of the adjacent ridge remains visible.'),
('vpc','simulation','vpc check.json --points','Observed and simulated percentiles','Each band describes variation of a percentile across 200 replicate studies. Compare the corresponding observed percentile with that band.'),
('nca-check','simulation','nca-check peaks.json --view percentiles','Prediction of sampled peaks','Each histogram places the observed summary for each participant within the simulated distribution for that participant. Sampling times constrain the maximum that can be observed.'),
('exposure-forest','exposure','exposure-forest --source continuous=standard.json --source sampled=alternate.json --reference continuous --metric area --metric peak --layout panels','Effect of the measurement schedule','Compare the sampled and continuous definitions for each metric relative to the continuous reference median. Repeated identical schedules can give an interval of zero width.'),
('sensitivity','fit','sensitivity slopes.json --subject P01 --view trajectory','Sensitivity over time','At a given time compare the signs of the prediction derivatives on the model chart. An early sample and a late sample can distinguish different combinations of parameters.'),
('slice','grid','slice slice --view tiles-contours','Contours over evaluated values','The tiles distinguish the computed values from the interpolated contour positions. The other coordinates stay fixed at the model anchor.'),
('surface','grid','surface slice','Height over two coordinates','Height represents the negative log likelihood on the same grid. A change of viewpoint can obscure a shallow direction. Check the flat view as well.'),
('vectors','grid','vectors slice --from gradients --representation identity-chart-euclidean','Local directions on the grid','Each arrow uses the retained partial derivatives with the Euclidean metric in this chart. The arrows have equal length. A change of chart can change the direction.'),
('decision','decision','decision shared.json --view objectives --x light --y heavy','Two losses for one dose','Of 60 candidates, 15 are nondominated within this set. Compare candidates along one axis while following the cost along the other. A preference between the groups requires another decision.'),
('covariate-search','search','covariate-search path.json','Which term entered the model','The search offers weight and sex effects on clearance and volume. Read the steps in order. A term can be considered in a different model after the first selection.'),
('covariate-effects','frem','covariate-effects joint-report','Covariate contrasts','Each row is a declared contrast from the full random effects model. Check the reference weight or category before interpreting the direction.'),
('frem-variability','frem','frem-variability joint-report','Fraction of variance explained','Compare the fraction explained by weight for clearance and volume. The denominator for each fraction is the variance of the corresponding random effect.'),
('covariate-correlation','frem','covariate-correlation joint-report --view joint','Joint covariance structure','Read the row and column labels to distinguish the effects on the model parameters from the covariate terms. A cell describes an association under the fitted joint model.'),
('qsp-fit','qsp','qsp-fit fitted.json','A held-out protocol','Check the experiment labels before comparing the fitted profiles with the held-out prediction. The calibration uses the measurements designated for fitting.'),
('model-map','fit','model-map oral/model.json','A structural map','Follow the depot row to the central column. A directed transfer and a dependence of an output on volume have different meanings.'),
]

# The same plot specification can have several exports. A separate build changes the layers.
VARIANTS = [
('curves','fit','observations dense --diagnostics dense --curve-source trace --trace dense --subject P01 --record-predictions --mark-sampled-maximum','Prediction between visits','The individual curve peaks on the probe grid at 1.70 h. The typical curve peaks at 1.60 h. The points at the six visits show where the fitted record predictions lie.'),
('groups','frem','observations frem/population.events.json --facet-by SEX --color-by WT --cuts WT=60,80','Weight groups within sex','Compare the same visit across panels. Each color identifies an interval of weight in kg. Values of 60 and 80 enter the higher interval at each cut.'),
('gradient','frem','observations frem/population.events.json --facet-by SEX --color-by WT --continuous-color','Weight on a continuous scale','The same 560 observations appear in both displays. A continuous color scale preserves the order of weights within each of the three groups.'),
('field','grid','slice slice --view gradient-contours','An interpolated field','Bilinear interpolation fills the spaces between the grid vertices. A narrow change of color need not coincide with an evaluated point.'),
('tangents','grid','vectors paths.json --from tangents --axes CL,V','Initial geodesic tangents','Project the initial velocities from the geometry report onto the two named chart coordinates. The arrows have fixed drawing length. Read the components in the table.'),
('lift','grid','surface slice --vectors --representation identity-chart-euclidean --azimuth 35 --elevation 28','Directions on the surface','The added arrows use derivatives retained by the exploration. Rotating the camera changes the apparent length of an arrow.'),
('movie','grid','surface moving','A third coordinate','Hold log absorption rate at each of three values. The static export shows one frame. Render the frames in sequence to follow the change in height.'),
('open-ridges','simulation','ridgeline --source oral=sim.json --design-records --unit mg/L --time-unit h --points 64 --fill transparent --overlap 2','Outlines of adjacent densities','Transparent interiors reveal both outlines when two distributions overlap. Read concentration along a ridge and compare locations across visits.'),
]
# Each name reuses a specification. Fields are export id, spec id, flags, heading and interpretation.
STYLES = [
('paper','observations','--theme light --theme-patch paper.json','Larger type and a lower legend','The same six observations and predictions appear under a different palette. The legend moves below the panel and the tick labels use one decimal place.'),
('night','observations','--theme dark','A dark background','Check marker contrast against the panel and read the two prediction lines where the curves approach one another.'),
('print','observations','--theme print','A monochrome proof','Compare the solid and dashed lines near the maximum. A legend that relies on hue alone is difficult to use in print.'),
('proof','envelope','--theme light --theme-patch paper.json --theme-patch clear.json --watermark Illustration','Two patches on a ribbon','The second patch removes the major grid, changes interval opacity and sets the watermark angle and size. The quantiles come from the original table.'),
('plan','surface','--view top-down','A view from above','The same surface seen from above gives a field of values. Compare the position of the low region with the tile display.'),
('markers','markers','--theme-patch paper.json --theme-patch symbols.json','Two layers reading one table','Squares and a dashed line read the same individual predictions. Circles show the six measurements. The role selects the same color for both prediction layers.'),
('steps','steps','','The empirical distribution of sampled peaks','Each jump gives the fraction with that observed maximum. Read the ordinate after a jump for the proportion at or below the corresponding concentration.'),
('area','area','','A smooth density of the same peaks','The filled area integrates a kernel density. The bandwidth is 0.08 mg/L. The apparent number of modes can change with the bandwidth.'),
]
SIZES = {'qsp-fit':(1040,930),'model-map':(1020,990),'covariate-effects':(1040,820),
         'posterior-trace':(940,680),'groups':(1000,590),'gradient':(1000,590)}
ANALYSES = {
 'custom':'Six visits after a 100 mg oral dose in 30 simulated participants. The CLI reads one CSV table through a shell loop.',
 'fit':'A 100 mg oral dose in 30 simulated participants, with six samples per participant.',
 'simulation':'Two hundred replicate studies simulated from the oral fit with seed 87.',
 'grid':'Clearance and volume in the oral model with the remaining coordinates held fixed.',
 'draws':'Two short NUTS chains for the oral study with the declared population prior.',
 'frem':'Eighty simulated participants with weight and sex recorded at baseline.',
 'search':'A COSSAC search in the 80-participant study with weight and sex.',
 'exposure':'Continuous and sampled predictions for the same typical oral profiles.',
 'decision':'A common dose evaluated under the two losses in Chapter 26.',
 'project':'The comparison named choices in the oral project from Chapter 29.',
 'qsp':'The ligand and receptor calibration with an intermediate ligand level held out.',
}
def build_command(name,builder):
    return f'mantra plot {builder} --output {name}.spec.json'

def render_command(name, source=None, flags=''):
    size=SIZES.get(name,(860,540))
    return f'mantra plot render {source or name}.spec.json --format svg --width {size[0]} --height {size[1]} {flags} --output {name}.svg'.replace('  ',' ')

EXTRA = {
 'steps':['python3 layers.py peaks'],
 'area':['python3 layers.py peaks'],
 'markers':['mantra plot theme light > light.json','python3 layers.py symbols','python3 layers.py markers'],
}


CUSTOM = [
    ('dots', 'A scatter plot from a blank draft', 'The six points give measured concentrations for P01. Only two of the five columns are mapped.'),
    ('cohort', 'A participant against the visit distribution', 'The line joins medians across 30 participants including P01. The ribbon spans the 10th to 90th percentiles at each visit. P01 lies above the median at all six visits.'),
]

def origin(name):
    if name in {'dots','cohort','steps','area'}:
        return 'From scratch'
    if name=='markers':
        return 'Modified layers'
    return 'Built-in builder'

def entries():
    for name,title,note in CUSTOM:
        yield name,'custom',title,note,['sh custom.sh',render_command(name)]
    base = {name:(group,builder) for name,group,builder,*_ in ROWS+VARIANTS}
    for name,group,builder,title,note in ROWS+VARIANTS:
        yield name,group,title,note,[build_command(name,builder),render_command(name)]
    for name,source,flags,title,note in STYLES:
        parent='observations' if name=='markers' else source
        group,builder=base.get(parent,('fit',None))
        commands=[build_command(parent,builder)] if builder else []
        yield name,group,title,note,commands+EXTRA.get(name,[])+[render_command(name,source,flags)]

PROJECT = [
    'mantra project add-theme --project lesson/trial --base light --patch paper.json --name journal',
    'python3 panels.py',
    'mantra project validate-plotset --project lesson/trial pair.json',
    'mantra project add-plotset --project lesson/trial pair.json --name pair',
    'mantra project render-plotset --project lesson/trial pair > made.json',
    'mantra project render-plotset --project lesson/trial pair --plot visits > repeat.json',
    """other=$(python3 -c 'import json; print(json.load(open("lesson/second.json"))["attempt_id"])')""",
    'mantra project render-plotset --project lesson/trial pair --plot visits --bind first="$other" > changed.json',
    """id=$(python3 -c 'import json; print(json.load(open("made.json"))["plots"][0]["figure_id"])')""",
    'mantra project export-figure --project lesson/trial "$id" --format svg --output original.svg',
    'mantra project resolve-figure --project lesson/trial --file original.svg',
    'mantra project verify-figure --project lesson/trial "$id" --file original.svg',
]
FRAMES = [
    'mantra plot frames movie.spec.json --format svg --output-dir frames',
    'mantra plot render movie.spec.json --format html --output rotate.html',
]
