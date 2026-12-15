FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY Locadora.csproj ./
RUN dotnet restore
COPY fonte/Program.cs fonte/Utils.cs fonte/FilmeDAO.cs fonte/FilmeControlador.cs ConexaoDB.cs ./
RUN dotnet publish --no-restore -c Release -o /out

FROM mcr.microsoft.com/dotnet/runtime:10.0
WORKDIR /app
COPY --from=build /out/ ./
COPY teste.sh ./
RUN sed -i 's/\r$//' teste.sh
USER $APP_UID
ENTRYPOINT ["dotnet", "Locadora.dll"]
