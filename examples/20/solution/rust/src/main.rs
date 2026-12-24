//! L'ouvrier : il demande du travail au serveur, l'exécute, et rend compte.
//!
//!     voyage                        travaille sur la file « voyages »
//!     voyage rejouer histoire.json  vérifie que le code actuel sait relire cette histoire
//!     voyage garder ID              écrit l'histoire du voyage ID. Le SDK Rust 1.4 ne relit pas le JSON de « temporal workflow show »
mod activites;
mod voyage;

use std::error::Error;
use temporalio_client::{Client, ClientOptions, Connection, ConnectionOptions, WorkflowHistory};
use temporalio_sdk::workflow_replayer::{WorkflowReplayer, WorkflowReplayerOptions};
use temporalio_sdk::{Runtime, Worker, WorkerOptions};

async fn connecter() -> Result<Client, Box<dyn Error>> {
    let adresse = std::env::var("TEMPORAL_ADDRESS").unwrap_or_else(|_| "127.0.0.1:7233".into());
    let connexion = Connection::connect(ConnectionOptions::new(format!("http://{adresse}").parse::<url::Url>()?).build()).await?;
    Ok(Client::new(connexion, ClientOptions::new("default").build())?)
}

async fn travailler() -> Result<(), Box<dyn Error>> {
    let moteur = Runtime::from_current_tokio(Default::default())?;
    let options = WorkerOptions::new("voyages").register_workflow::<voyage::Voyage>()?.register_activities(activites::Activites).build();
    let mut ouvrier = Worker::new(&moteur, connecter().await?, options)?;
    println!("prêt");
    ouvrier.run().await?;
    Ok(())
}

async fn rejouer(fichier: &str) -> Result<(), Box<dyn Error>> {
    let histoire = WorkflowHistory::from_json(&std::fs::read(fichier)?)?;
    let options = WorkflowReplayerOptions::new().register_workflow::<voyage::Voyage>()?.build();
    WorkflowReplayer::new(options)?.replay_workflow(histoire).await?;
    println!("histoire relue sans écart");
    Ok(())
}

async fn garder(ident: &str) -> Result<(), Box<dyn Error>> {
    let histoire = connecter().await?.get_workflow_handle::<voyage::Voyage>(ident).fetch_history(Default::default()).to_json().await?;
    println!("{}", String::from_utf8(histoire)?);
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    match arguments.iter().map(String::as_str).collect::<Vec<_>>()[..] {
        ["rejouer", fichier] => rejouer(fichier).await,
        ["garder", ident] => garder(ident).await,
        _ => travailler().await,
    }
}
