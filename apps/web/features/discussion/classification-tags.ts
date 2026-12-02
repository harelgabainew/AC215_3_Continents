import type { SourceRecord } from '@/api/discussion-contracts';
type Classification = SourceRecord['classification'];
type Tag = { label: string; uncertain: boolean };
const stanceLabels = {
  supports: 'Supports main post',
  refutes: 'Opposes main post',
  mixed: 'Mixed position',
  neutral: 'Neutral position',
  unclear: 'Position unclear',
};
const contentLabels = {
  argument: 'Argument',
  factual_assertion: 'Factual statement',
  opinion: 'Opinion',
  question: 'Question',
  reaction: 'Reaction',
};
export function fieldUncertain(classification: Classification, field: string) {
  return (
    classification.status === 'unavailable' ||
    classification.uncertainties.some(
      (message) =>
        message.startsWith(`${field}:`) ||
        message.startsWith(`classification:${field}:`),
    )
  );
}

/** Independent labels; partial extraction alone does not erase every classification. */
export function classificationTags(
  classification: Classification,
  main = false,
): Tag[] {
  if (classification.status === 'unavailable')
    return [{ label: 'Classification unavailable', uncertain: true }];
  const stanceUncertain = fieldUncertain(classification, 'stance');
  const tags: Tag[] = main
    ? []
    : [
        {
          label:
            stanceLabels[stanceUncertain ? 'unclear' : classification.stance],
          uncertain: stanceUncertain || classification.stance === 'unclear',
        },
      ];
  for (const [key, label] of Object.entries(contentLabels)) {
    const uncertain = fieldUncertain(classification, `type_${key}`);
    if (uncertain || classification.content_types.some((type) => type === key))
      tags.push({
        label: `${label}${uncertain ? ' · uncertain' : ''}`,
        uncertain,
      });
  }
  const unknownLanguage =
    classification.inflammatory_present === null ||
    fieldUncertain(classification, 'inflammatory') ||
    fieldUncertain(classification, 'inflammatory_present');
  if (unknownLanguage)
    tags.push({ label: 'Language flag unknown', uncertain: true });
  else if (classification.inflammatory_present)
    tags.push({ label: 'Inflammatory language', uncertain: true });
  // A partial classification is not flagged as a whole: any one choice below
  // the confidence threshold makes it partial, including span boundaries that
  // no tag shows. The uncertain fields above carry their own marks.
  return tags;
}
