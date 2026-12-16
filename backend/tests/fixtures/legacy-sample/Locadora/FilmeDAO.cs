using MySql.Data.MySqlClient;

namespace Locadora
{
    public class FilmeDAO
    {
        // RN: um filme com copias alugadas nao pode ser excluido.
        public bool Excluir(int id, MySqlConnection conn)
        {
            var cmd = new MySqlCommand("DELETE FROM filmes WHERE id = @id AND alugados = 0", conn);
            cmd.Parameters.AddWithValue("@id", id);
            return cmd.ExecuteNonQuery() > 0;
        }
    }
}
