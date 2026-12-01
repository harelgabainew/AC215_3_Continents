import type { PreparationResult } from '@/api/preparation';

const labels = {
  ready: 'Ready for numerical checking',
  needs_input: 'More context is needed',
  partial_ready: 'Some checks are ready',
  failed: 'Preparation could not finish',
  cancelled: 'Preparation cancelled',
  expired: 'Preparation expired',
  not_verifiable: 'No asserted numerical check',
};

/** Read-only contract preview. Not connected to the input flow until milestone B. */
export function PreparationReview({ result }: { result: PreparationResult }) {
  return (
    <section aria-label="Claim preparation">
      <h2>{labels[result.status]}</h2>
      <p>This describes what can be checked. It is not a factual verdict.</p>
      {result.predicates?.map((predicate) => {
        const meaning = predicate.interpretation;
        return (
          <article key={predicate.id}>
            <blockquote>{predicate.evidence.text}</blockquote>
            <p>{meaning.description}</p>
            <dl>
              <dt>Measure</dt>
              <dd>{meaning.metric ?? 'Unresolved'}</dd>
              <dt>Calculation</dt>
              <dd>
                {meaning.operation} ({meaning.transform})
              </dd>
              <dt>Periods</dt>
              <dd>{meaning.periods?.join(' → ') || 'Unresolved'}</dd>
              {meaning.quantity_quote && (
                <>
                  <dt>Stated amount</dt>
                  <dd>{meaning.quantity_quote}</dd>
                </>
              )}
              <dt>Status</dt>
              <dd>{predicate.status.replaceAll('_', ' ')}</dd>
            </dl>
            {predicate.issues?.map((issue) => (
              <p key={issue.code}>{issue.message}</p>
            ))}
          </article>
        );
      })}
      {!!result.questions?.length && (
        <aside aria-label="Clarification questions">
          {result.questions.map((question) => (
            <p key={question.id}>{question.text}</p>
          ))}
        </aside>
      )}
      {result.issues?.map((issue) => (
        <output key={issue.code}>{issue.message}</output>
      ))}
    </section>
  );
}
