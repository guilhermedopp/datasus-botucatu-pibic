# Conferência com o TabNet

Consulta feita em 22/12/2026 em <http://tabnet.datasus.gov.br/cgi/deftohtm.exe?sih/cnv/nrsp.def> (morbidade
hospitalar do SUS por local de residência, São Paulo): município de Botucatu, internações por ano de
atendimento, arquivos processados de jan/2015 a out/2026, nos mesmos três grupos da CID-10.

| Grupo | TabNet | Pipeline | Diferença |
|---|---|---|---|
| Respiratórias (J00–J99) | 14.304 | 14.291 | −13 |
| Cardiovasculares (I00–I99) | 14.264 | 14.254 | −10 |
| Diarreicas (A00–A09) | 381 | 377 | −4 |
| **Total** | **28.949** | **28.922** | **−27 (0,1%)** |

Dos 33 totais por grupo e ano, 17 são iguais e nos outros faltam de 1 a 5 internações. O pipeline nunca passa
do TabNet. Os valores por ano estão em [comparacao_tabnet.csv](comparacao_tabnet.csv).

**Explicação provável, não confirmada registro a registro:** internações em hospitais de outros estados, que o
pipeline não lê (só os arquivos RD de São Paulo). A tabela do TabNet por hospital, só com os paulistas, também
soma menos que o total por residência (12 a menos nas cardiovasculares e 15 nas respiratórias).
