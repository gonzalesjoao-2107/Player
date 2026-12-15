using System;
using MySql.Data.MySqlClient;

namespace Gerenciamento_de_Filmes_de_Locadora
{
    internal class ConexaoDB
    {
        public static MySqlConnection fazconexao()
        {
            var config = new MySqlConnectionStringBuilder
            {
                Server = "mysql",
                Database = "db_locadora",
                UserID = "piloto",
                Password = Environment.GetEnvironmentVariable("MYSQL_PASSWORD")
                    ?? throw new InvalidOperationException("MYSQL_PASSWORD ausente"),
                ConnectionTimeout = 5
            };
            return new MySqlConnection(config.ConnectionString);
        }
    }
}
