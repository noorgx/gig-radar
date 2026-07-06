"""GraphQL documents for the Upwork public API (https://api.upwork.com/graphql).

IMPORTANT: written from public documentation. Field names MUST be validated
against the live schema (introspection or the GraphQL explorer in the Upwork
developer console) once the API key is approved. The response mappers in
api.py read defensively, so a missing field degrades to None instead of crashing.
"""

JOB_SEARCH = """
query jobSearch($query: String, $first: Int, $after: String) {
  marketplaceJobPostingsSearch(
    marketPlaceJobFilter: { searchExpression_eq: $query, pagination_eq: { first: $first, after: $after } }
    searchType: USER_JOBS_SEARCH
    sortAttributes: [{ field: RECENCY }]
  ) {
    totalCount
    pageInfo { hasNextPage endCursor }
    edges {
      node {
        id
        title
        description
        ciphertext
        job { contractTerms { contractType } }
        amount { rawValue currency }
        hourlyBudgetMin { rawValue }
        hourlyBudgetMax { rawValue }
        experienceLevel
        category
        subcategory
        skills { name }
        duration
        engagement
        totalApplicants
        createdDateTime
        publishedDateTime
        client {
          totalHires
          totalPostedJobs
          totalSpent { rawValue }
          verificationStatus
          totalReviews
          totalFeedback
          location { country city }
        }
      }
    }
  }
}
"""

MY_PROFILE = """
query myProfile {
  user {
    id
    nid
    name
    freelancerProfile {
      fullName
      title
      description
      hourlyRate { rawValue }
      skills { name }
      totalEarnings
      jobSuccessScore
    }
  }
}
"""

MY_CONTRACTS = """
query myContracts($first: Int, $after: String) {
  contractSearch(filter: {}, pagination: { first: $first, after: $after }) {
    totalCount
    pageInfo { hasNextPage endCursor }
    edges {
      node {
        id
        title
        status
        contractType
        hourlyChargeRate { rawValue }
        budget { rawValue }
        startDateTime
        endDateTime
        totalCharge { rawValue }
        client { name }
      }
    }
  }
}
"""
