"""Select a small group of fields for an analyst reviewing one marginal fit."""
import json
import sys


def summary(fit):
    evaluation = fit['population_evaluation']
    uncertainty = fit.get('uncertainty')
    return dict(objective_name=evaluation['objective_name'], objective=fit['objective'],
                converged=fit['converged'], iterations=len(fit['iterations']),
                total=evaluation['total_subjects'], evaluated=evaluation['evaluated_subjects'],
                failed=evaluation['failed_subjects'],
                qualified=None if uncertainty is None else uncertainty['qualification']['qualified'])


if __name__ == '__main__':
    for name in sys.argv[1:]:
        with open(name) as source:
            print(json.dumps(summary(json.load(source))))
