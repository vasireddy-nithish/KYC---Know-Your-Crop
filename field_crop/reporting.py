"""Generate field-only reports from the reproducible training run."""
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from field_crop.config import FEATURES, FEATURE_NAMES, RESULTS


def save_plot(figure, name):
    figure.savefig(RESULTS / f'field_crop_{name}.png', dpi=150, bbox_inches='tight')
    plt.close(figure)


def eda(dataset):
    class_counts = dataset['label'].value_counts().sort_index()
    class_counts.rename_axis('crop').reset_index(name='count').to_csv(
        RESULTS / 'field_crop_class_distribution.csv', index=False
    )
    dataset[FEATURES].describe().T.rename_axis('feature').to_csv(RESULTS / 'field_crop_feature_summary.csv')
    dataset[FEATURES].corr().to_csv(RESULTS / 'field_crop_feature_correlations.csv')

    figure, axes = plt.subplots(2, 4, figsize=(13, 7), layout='constrained')
    for feature, axis in zip(FEATURES, axes.flat):
        axis.hist(dataset[feature], bins=24, color='#247348', edgecolor='white')
        axis.set_title(FEATURE_NAMES[feature])
        axis.set_ylabel('Samples')
    axis = axes.flat[-1]
    axis.bar(range(len(class_counts)), class_counts, color='#466a91')
    axis.set_title('22 crops (100 records each)')
    axis.set_xticks([])
    axis.set_ylabel('Samples per crop')
    figure.suptitle('Field crop reference dataset')
    save_plot(figure, 'eda')


def plot_comparison(metrics):
    frame = pd.DataFrame(metrics).sort_values('cv_macro_f1_mean')
    positions = np.arange(len(frame))
    figure, axis = plt.subplots(figsize=(9, 5), layout='constrained')
    axis.errorbar(frame['cv_macro_f1_mean'], positions + .11, xerr=frame['cv_macro_f1_std'],
                  fmt='o', label='Training CV mean ± fold SD', color='#247348')
    axis.scatter(frame['test_macro_f1'], positions - .11, marker='D', color='#466a91',
                 label='Final held-out test')
    axis.set_yticks(positions, frame['model'].str.replace('_', ' '))
    axis.set_xlabel('Macro F1 (1 = highest)')
    axis.set_title('Field classifier comparison')
    axis.grid(axis='x', alpha=.25)
    axis.legend(loc='lower right')
    save_plot(figure, 'model_comparison')


def plot_confusion(matrix, labels, model):
    figure, axis = plt.subplots(figsize=(10, 9), layout='constrained')
    image = axis.imshow(matrix, cmap='Greens', vmin=0)
    axis.set_xticks(range(len(labels)), labels, rotation=60, ha='right')
    axis.set_yticks(range(len(labels)), labels)
    axis.set_xlabel('Predicted crop')
    axis.set_ylabel('Dataset label')
    axis.set_title(f'Held-out confusion matrix · {model.replace("_", " ")}')
    for row, column in zip(*np.nonzero(matrix)):
        value = matrix[row, column]
        axis.text(column, row, str(value), ha='center', va='center', fontsize=8,
                  color='white' if value > matrix.max() / 2 else '#193125')
    figure.colorbar(image, ax=axis, shrink=.8, label='Test samples')
    save_plot(figure, 'confusion_matrix')


def plot_importance(importance):
    frame = pd.DataFrame(importance).sort_values('permutation_mean')
    names = frame['feature'].map(FEATURE_NAMES)
    figure, axes = plt.subplots(1, 2, figsize=(12, 5), layout='constrained')
    axes[0].barh(names, frame['permutation_mean'], xerr=frame['permutation_std'], color='#247348')
    axes[0].set_xlabel('Mean held-out macro F1 decrease ± repeat SD')
    axes[0].set_title('Permutation importance')
    axes[1].barh(names, frame['model_importance'], color='#466a91')
    axes[1].set_xlabel('Method-specific score (see CSV)')
    axes[1].set_title('Model-specific importance')
    figure.suptitle('Global importance · association with model behavior')
    save_plot(figure, 'feature_importance')


def explain_examples(examples):
    rows = [
        {'case': name, 'crop': item['baseline']['recommended_crop'], **feature}
        for name, item in examples.items() for feature in item['baseline']['local_explanation']['features']
    ]
    frame = pd.DataFrame(rows)
    frame.to_csv(RESULTS / 'field_crop_local_explanations.csv', index=False)
    rice = frame.loc[frame['case'] == 'dataset_rice_example'].sort_values('probability_delta_pp')
    colors = rice['reference_support'].map({'supported': '#247348', 'low_support': '#843d24'})
    figure, axis = plt.subplots(figsize=(9, 5), layout='constrained')
    axis.barh(rice['feature'].map(FEATURE_NAMES), rice['probability_delta_pp'], color=colors)
    axis.axvline(0, color='#343c42', linewidth=1)
    axis.set_xlabel('Original score minus median-substitution score (percentage points)')
    axis.set_title('Local explanation · rice example')
    axis.grid(axis='x', alpha=.15)
    axis.text(.98, .04, 'Brown indicates low support after substitution', color='#843d24',
              ha='right', transform=axis.transAxes)
    save_plot(figure, 'local_explanation')


def plot_support(holdout, unfamiliar, threshold):
    figure, axis = plt.subplots(figsize=(9, 5), layout='constrained')
    bins = np.histogram_bin_edges(np.r_[holdout, unfamiliar], bins=40)
    axis.hist(holdout, bins=bins, alpha=.78, color='#247348', label='Held-out dataset rows')
    axis.hist(unfamiliar, bins=bins, alpha=.65, color='#466a91', label='Synthetic in-range feature combinations')
    axis.axvline(threshold, color='#843d24', linestyle='--', label='Validation cutoff')
    axis.set_xlabel('Mean standardized five-neighbor distance')
    axis.set_ylabel('Rows')
    axis.set_title('Field training-support diagnostics')
    axis.legend()
    save_plot(figure, 'training_support')


def plot_robustness(examples):
    scenarios = [key.replace('_', ' ') for key in examples]
    positions = np.arange(len(scenarios))
    figure, axis = plt.subplots(figsize=(9, 5), layout='constrained')
    for offset, key, label, color in [(-.23, 'top1_retention', 'Top crop retained', '#247348'),
                                      (0, 'top3_retention', 'Top-three set retained', '#466a91'),
                                      (.23, 'support_retention', 'Trial has training support', '#843d24')]:
        bars = axis.bar(positions + offset, [item[key] for item in examples.values()], width=.23, label=label, color=color)
        axis.bar_label(bars, fmt='%.2f', padding=4, fontsize=9)
    axis.set_xticks(positions, scenarios)
    axis.set_ylim(0, 1.12)
    axis.set_ylabel('Fraction of trials')
    axis.set_title('Seeded field perturbation examples')
    axis.legend(loc='upper center', bbox_to_anchor=(.5, -.12), ncols=3, frameon=False)
    save_plot(figure, 'robustness')
