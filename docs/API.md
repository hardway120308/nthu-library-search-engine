# API Documentation

## Endpoints

### Search API

Return all the book that satisfies one of the token in the keyword user enter
in the order of the relevance of the books with the keyword. 

Books that are more related to the keyword appears in the response earlier.

For each book, only returns the source id, title and the authors of the book

**endpoint**: GET /api/search

**parameters**:
| parameter name | type | location | required |
|:---|:---:|:---:|:---:|
| keyword | string | query | yes |
| threshold | number | query | no |

`threshold` is an optional finite, non-negative minimum raw BM25F score. BM25F
scores do not have a fixed upper bound. Ranking uses separately normalized book
fields; subject searches apply a higher weight to subject terms than keyword
searches.

**example request**:
```
curl http://127.0.0.1:8000/api/search?keyword=CSS
```

**success response**:
```
[
    {
        "source_id":"alma990030531000206774",
        "title":"CSS3學習手冊",
        "authors":[
            {
                "name":"unknown"
            }
        ]
    },
    {
        "source_id":"alma990010424840206774",
        "title":"CSS網站佈局與美化",
        "authors":[
            {
                "name":"unknown"
            }
        ]
    },

    (omitted)
]
```

when no book is matched:
```
[]
```

### Single Book API

Return the book according to the given source id.
Information returned includes: source id, title, cover, publish year, summary, language, ISBN, publisher, author,
            and subject.

endpoint: GET /api/book

parameters:
| parameter name | type | location | required |
|:---|:---:|:---:|:---:|
| source_id | string | query | yes |

example request:
```
curl http://127.0.0.1:8000/api/book?source_id=alma990002041110206774
```

success response:
```
{
    "source_id":"alma990002041110206774",
    "title":"PHP 4完整學習",
    "cover":null,
    "publish_year":0,
    "summary":"",
    "language":"中文",
    "isbn":"unknown:alma990002041110206774",
    "publisher":{"name":"臺北市 : 碁峰資訊"},
    "authors":[
        {
            "name":"unknown"
        }
    ],
    "subjects":[
        {
            "name":"資料庫管理系統"
        },
        {
            "name":"PHP(電腦程式語言)"
        },
        {
            "name":"網路資料庫"
        }
    ]
}
```

error response:
error code: 404
```
{
    "detail":"book not found"
}
```


