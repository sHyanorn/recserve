# Amendments to the registration of the candidate for 0.6.0

To [candidate-060.md](candidate-060.md), which was registered at 4758305997655a2a3c83e7dfa130a41442efc4a3.

## 2026-12-27: Iowa's file cannot be had, so nothing is decided

**This registration decides nothing.** Its section 8 says so for the case that "a file cannot be had at all".

- **What happened.** The four parts were started on four machines at 16:21Z. `small` asks for Iowa's file first. The server, idh-be.iowa.gov, answered 403 with Cloudflare's error 1010, by which a site refuses a client for what it is, here Python's own. The robots.txt of data.iowa.gov also names some dozens of programs of AI companies that are to stay out. The address of the older interface, m3tr-qhgy, answers 404, and no other official way that a program can take was found.
- **Nobody tried another client or another name for it.** A site that refuses is not to be got round.
- **The file is public, and a person could download it with a browser.** A reader proposed to ask one. The PM did not take it up: it needs somebody at a computer, nobody could say when, and the run does not wait for it.
- The PM stopped the other three parts at once:

  | Part | Begun | What ran | Stopped | Results | What its file says |
  |---|---|---|---|---:|---|
  | `x5` | 16:21:30Z | `orders` from 16:21:36Z to 16:26:37Z, `ask` from 16:26:43Z | 16:27:16Z | 0 of 80 | b29f7db83e0f, SHA-256 d63e064c416607b008980360343c8c00df843848522da86766443a8da466cfab |
  | `health` | 16:21:32Z | `orders` to its end, `ask` from 16:21:53Z | 16:27:24Z | 0 of 16 | 126bb2d53e86, SHA-256 aebbb49ce2ef11f0f09a659042dbeb8963add29e8b45cb28d7c32f2bb929ba51 |
  | `pet` | 16:21:51Z | `orders` to its end, `ask` from 16:22:12Z | 16:27:22Z | 0 of 16 | 56873329aa77, SHA-256 5c77d02b7e7e211c82d3c1e58f67f36b55e26ec409814991b39a7470d1a71eef |
  | `small` | 16:21:31Z | the first download, which was refused | | nothing was taken | |

- **Nobody has seen a figure, since there was none.** The three files hold the SHA-256 of the downloads and the times of the steps. What was downloaded and made of it is deleted.
- **An amendment cannot mend this.** By section 8 one may mend a program, and changes no set. So there is a second registration, [candidate-060-2.md](candidate-060-2.md), which is this one without Iowa. It has a commit of its own, and all four parts begin anew. The PM decided it before any part had a result (D339).
- Once there is a table, a line beside it says whether the new downloads of `x5`, `health` and `pet` are the files that these three name.
