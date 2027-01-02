# Interview questions

Try to answer out loud before you open ANSWERS.md. The numbers match. Each group goes from easy to hard.

## A. The whole project

1. What does your project do? Answer in 30 seconds.
2. What is RAG, and where is it in your project?
3. What happens from the moment a user presses "Show my answer"?
4. Why did you not just ask an LLM the question?
5. Why did you not use LangChain or a vector database?
6. Where does your project fail?
7. How would you change it for 100,000 rules?

## B. Date filter

8. Why do the rules need dates?
9. Why filter before search, and not after?
10. Why can embeddings not handle the dates?
11. Why does the Ombudsman rule use a different date?
12. What happens if the user picks the wrong problem?

## C. Compensation

13. How do you calculate the compensation? Give an example.
14. Why does the LLM not calculate it?
15. What do you show if no rule matches the date?
16. Why do you say "possible" compensation?

## D. Meaning search

17. What is an embedding?
18. Which model do you use, and why?
19. What is cosine similarity?
20. Why did you write summaries? What changed?
21. Is a score of 0.5 good?
22. Did you tune the summaries on your test questions?

## E. BM25

23. What is BM25, in simple words?
24. What do IDF, k1 and b do?
25. Why do you need BM25 if you have embeddings?
26. Where does your BM25 fail?

## F. Merging with RRF

27. What is RRF?
28. Why not add the two scores?
29. Why is k = 60?
30. What information does RRF lose?
31. Can hybrid search be worse than meaning search alone?

## G. LLM and its checks

32. What is in your prompt?
33. How do you stop the LLM from inventing rules or amounts?
34. What does the user see if a check fails?
35. What is prompt injection, and how do you handle it?
36. Give a wrong reply that still passes your checks.
37. Did you test it with a real LLM?

## H. Evaluation and testing

38. What is Recall@1? What is Recall@3?
39. Why do you not report Recall@5?
40. How did you test the project?
41. What are your evaluation results?
42. What is p95, and why not use the average?
43. How would you measure the quality of the LLM's explanations?

## I. Privacy and API

44. What private data do you handle, and how do you protect it?
45. How do you tell a phone number from a UPI reference?
46. How does your rate limit work, and where does it fail?

## J. Honest questions

47. Did you use AI to build this?
48. What is the weakest part?
49. What would you do next?
