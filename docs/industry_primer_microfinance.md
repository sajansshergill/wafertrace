# Microfinance primer

Microfinance lends small amounts to borrowers who often lack collateral. A common design is **group lending**: several borrowers form a joint-liability group, and repayment by one member is tied to the standing of the others.

## Repayment schedules

Loans are repaid on a fixed calendar, often weekly or monthly. Days late on each installment is an early warning signal. A borrower who starts paying a few days late is more likely to miss a later installment than a borrower who stays current.

## Why officer notes matter

Loan officers visit borrowers and write short field notes: the purpose of the loan, whether a payment was late or partial, and the reason given, such as cash flow, illness, or a failed harvest. Those notes carry signals that the repayment table alone does not. Extracting them into branch, officer, group, purpose, issue, and reason makes the notes usable in a risk model.

## Branches, officers, and inclusion

Delinquency can concentrate in one branch or with one officer even when the product is the same. Commonality analysis asks which of those entities is over-represented among late loans. Country-level financial inclusion, such as account ownership, is context for why the same product behaves differently across markets. It is not a substitute for the loan-level ranking.

## What WaferTrace does with this

Field notes go through the same extraction harness as fab shift logs. Repayment history becomes a sequence and a borrower-by-month grid. Groups, officers, and branches become a graph and a tree. The same commonality ranking used for chambers is applied to officers and branches.
