import { mulberry32 } from '../runtime/mulberry32';
import { setSource } from '../runtime/rng';
import { companySubtitle } from './regions';
import { addCompany, addNode, createScene, domainOf } from './state';

describe('the subtitle over an ontology on the canvas', () => {
  beforeEach(() => setSource(mulberry32(1)));
  afterEach(() => setSource(null));

  it('states the counts only: no description of the ontology and no data sources', () => {
    const s = createScene();
    const c = addCompany(s, 'Northwind Industries', 'industrial pumps · 4 plants · 2,300 people');
    const production = domainOf(s, 'production', c);
    const plant = addNode(s, { label: 'Plant', kind: 'concept', domain: production, company: c, x: 0, y: 0 });
    addNode(s, { label: 'ERP', kind: 'source', domain: production, company: c, x: 10, y: 0 });
    expect(companySubtitle(s, c, [plant])).toBe('1 domain product · 1 concept');
  });
});
