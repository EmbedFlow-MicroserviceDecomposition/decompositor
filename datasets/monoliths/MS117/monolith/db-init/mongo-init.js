// Creates the fights user. The fights collection starts empty (as in the original deployment, which does not run the
// Liquibase seed of rest-fights).
db.createUser(
    {
        user: "superfight",
        pwd: "superfight",
        roles: [
            { role: "readWrite", db: "fights" }
        ]
    }
)
