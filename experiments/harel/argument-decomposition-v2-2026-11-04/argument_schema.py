"""Experimental envelope only; production contracts are unchanged."""
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator


class Record(BaseModel):
    model_config=ConfigDict(extra='forbid')


class Span(Record):
    text:str
    start:int=Field(ge=0)
    end:int=Field(gt=0)


class Statement(Span):
    id:str
    assertion_mode:Literal['asserted','hypothetical','alternative','uncertain']
    statement_type:Literal['historical_numeric','forecast','non_quantitative','unknown']
    negated:bool
    date_context:str
    subject_context:str


class Link(Record):
    id:str
    premise_ids:list[str]=Field(min_length=1)
    conclusion_id:str
    premise_combination:Literal['all_of','any_of']
    relation:Literal['asserted_inference','conditional','contrast']
    inference_kind:Literal['unspecified','causal','predictive']
    polarity:Literal['positive','negative']
    connective:Span|None
    assessment_status:Literal['not_assessed']='not_assessed'
    matched_rule_id:None=None


class Argument(Record):
    schema_version:Literal['argument-experiment-0.1']='argument-experiment-0.1'
    submitted_text:str=Field(max_length=8000)
    status:Literal['complete','partial','no_claims','overflow','error']
    statements:list[Statement]=Field(max_length=6)
    links:list[Link]=Field(max_length=12)
    disjunction:list[str]
    coverage:dict
    uncertainties:list[str]=Field(default_factory=list)
    provenance:dict

    @model_validator(mode='after')
    def check_references(self):
        ids={c.id for c in self.statements}
        if len(ids)!=len(self.statements):raise ValueError('Duplicate statement IDs')
        previous=0
        for c in self.statements:
            if c.start<previous or c.end<=c.start or self.submitted_text[c.start:c.end]!=c.text:raise ValueError('Invalid or overlapping statement span')
            previous=c.end
            for ref in (c.date_context,c.subject_context):
                if ref not in {'self','none','argument','unresolved'}|ids:raise ValueError('Unknown context reference')
                if ref==c.id:raise ValueError('Use self for own context')
        if len({l.id for l in self.links})!=len(self.links):raise ValueError('Duplicate link IDs')
        seen=set()
        for l in self.links:
            if l.conclusion_id not in ids or not set(l.premise_ids)<=ids or l.conclusion_id in l.premise_ids:raise ValueError('Dangling or self inference')
            if len(set(l.premise_ids))!=len(l.premise_ids):raise ValueError('Duplicate premise')
            key=(tuple(sorted(l.premise_ids)),l.conclusion_id,l.relation,l.inference_kind,l.polarity)
            if key in seen:raise ValueError('Duplicate link')
            seen.add(key)
            if l.connective and self.submitted_text[l.connective.start:l.connective.end]!=l.connective.text:raise ValueError('Invalid connective span')
        if not set(self.disjunction)<=ids or len(self.disjunction)!=len(set(self.disjunction)) or len(self.disjunction)==1:raise ValueError('Invalid disjunction')
        return self
