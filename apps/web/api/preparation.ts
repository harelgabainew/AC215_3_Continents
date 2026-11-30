import schema from './generated/preparation-schema.ts';
import type { PreparationResult } from './generated/preparation_result.ts';
import { matchesSchema } from './schema-validation.ts';

export type { PreparationResult };

/** Browser boundary for fully serialized server results, never executable input. */
export function isPreparationResult(
  value: unknown,
): value is PreparationResult {
  if (!matchesSchema(value, schema)) return false;
  try {
    const result = value as PreparationResult;
    const { source, context = [] } = result.request;
    new Intl.DateTimeFormat('en', { timeZone: result.request.time_zone });
    const contexts = new Set(context.map((c) => c.id));
    if (
      contexts.size !== context.length ||
      contexts.has(source.id) ||
      context.some((c) => c.source_id !== source.id)
    )
      return false;
    if (
      new TextEncoder().encode(
        [source.text, ...context.map((c) => c.text)].join(''),
      ).length > 24000
    )
      return false;
    const predicates = result.predicates ?? [];
    const ids = new Set(predicates.map((p) => p.id));
    if (ids.size !== predicates.length) return false;
    for (const p of predicates) {
      const spec = p.interpretation;
      if (
        p.source_id !== source.id ||
        p.evidence.end <= p.evidence.start ||
        Array.from(source.text)
          .slice(p.evidence.start, p.evidence.end)
          .join('') !== p.evidence.text ||
        p.evidence.end > Array.from(source.text).length
      )
        return false;
      const linked = p.context_ids ?? [];
      if (
        new Set(linked).size !== linked.length ||
        linked.some((id) => !contexts.has(id))
      )
        return false;
      const allowed = new Set([source.id, ...linked]);
      if (
        [
          'metric',
          'periods',
          'quantity',
          'operation',
          'ownership',
          'context',
        ].some((f) => !p.field_sources[f as keyof typeof p.field_sources])
      )
        return false;
      if (
        Object.entries(p.field_sources).some(
          ([field, refs]) =>
            !refs ||
            (!refs.length && (field !== 'context' || linked.length > 0)) ||
            refs.length > 9 ||
            new Set(refs).size !== refs.length ||
            refs.some((id: string) => !allowed.has(id)),
        )
      )
        return false;
      const periods = spec.periods ?? [];
      if (
        periods.some(
          (p) => !/^(?:\d{4}-(?:0[1-9]|1[0-2])|\d{4}Q[1-4])$/.test(p),
        )
      )
        return false;
      if (new Set(spec.missing).size !== (spec.missing ?? []).length)
        return false;
      if ((spec.quantity == null) !== (spec.quantity_quote == null))
        return false;
      if (
        spec.quantity_quote &&
        (!p.evidence.text.includes(spec.quantity_quote) ||
          ![
            ...spec.quantity_quote.matchAll(
              /(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?/g,
            ),
          ]
            .map((m) => m[0].replaceAll(',', ''))
            .includes(spec.quantity!))
      )
        return false;
      if (p.status === 'ready') {
        const check = p.claim?.verification_check;
        if (
          !check ||
          p.issues?.length ||
          spec.ownership !== 'asserted' ||
          spec.missing?.length ||
          spec.negated ||
          check.right ||
          check.left.magnitude ||
          check.left.daily
        )
          return false;
        if (
          p.claim?.claim_id !== p.id ||
          p.claim.claim_text !== p.evidence.text ||
          p.claim.series_id !== spec.metric ||
          check.left.series.length !== 1 ||
          check.left.series[0] !== spec.metric ||
          check.left.transform !== spec.transform ||
          check.kind !== spec.operation
        )
          return false;
        if (
          JSON.stringify(check.periods) !== JSON.stringify(periods) ||
          [
            'quantity',
            'measure',
            'scale',
            'operator',
            'direction',
            'range_ties',
          ].some(
            (k) =>
              check[k as keyof typeof check] !== spec[k as keyof typeof spec],
          )
        )
          return false;
      } else if (p.claim != null) return false;
      if (
        p.status === 'needs_input' &&
        !p.issues?.some((i) =>
          ['missing_context', 'ambiguous_meaning'].includes(i.kind),
        )
      )
        return false;
    }
    const questions = result.questions ?? [];
    if (new Set(questions.map((q) => q.id)).size !== questions.length)
      return false;
    if (
      questions.some(
        (q) =>
          !predicates
            .find((p) => p.id === q.predicate_id)
            ?.issues?.some(
              (i) =>
                i.code === q.issue_code &&
                i.field === q.field &&
                ['missing_context', 'ambiguous_meaning'].includes(i.kind),
            ),
      )
    )
      return false;
    const ready = predicates.filter((p) => p.status === 'ready').length;
    if (
      result.status === 'ready' &&
      (!ready ||
        ready !== predicates.length ||
        questions.length ||
        result.issues?.length)
    )
      return false;
    if (
      result.status === 'partial_ready' &&
      (!ready || (ready === predicates.length && !result.issues?.length))
    )
      return false;
    if (result.status === 'needs_input' && (ready || !questions.length))
      return false;
    if (result.argument) {
      const graph = result.argument;
      if (
        graph.submitted_text !== source.text ||
        graph.statements.length !== predicates.length ||
        new Set(graph.statements.map((s) => s.interpretation_key)).size !==
          predicates.length
      )
        return false;
      if (
        graph.statements.some(
          (s, i) =>
            s.id !== predicates[i].id ||
            s.text !== predicates[i].evidence.text ||
            s.start !== predicates[i].evidence.start ||
            s.end !== predicates[i].evidence.end,
        )
      )
        return false;
      if (graph.disjunction.some((id) => !ids.has(id))) return false;
      if (new Set(graph.links.map((l) => l.id)).size !== graph.links.length)
        return false;
      for (const link of graph.links) {
        if (
          !ids.has(link.conclusion_id) ||
          link.premise_ids.includes(link.conclusion_id) ||
          new Set(link.premise_ids).size !== link.premise_ids.length ||
          link.premise_ids.some((id) => !ids.has(id))
        )
          return false;
        if (
          link.connective &&
          Array.from(source.text)
            .slice(link.connective.start, link.connective.end)
            .join('') !== link.connective.text
        )
          return false;
      }
    }
    return true;
  } catch {
    return false;
  }
}
