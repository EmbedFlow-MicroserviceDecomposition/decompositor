package tools.descartes.teastore;

import jakarta.servlet.ServletContextEvent;
import jakarta.servlet.ServletContextListener;
import jakarta.servlet.annotation.WebListener;
import tools.descartes.teastore.image.setup.SetupController;
import tools.descartes.teastore.persistence.repository.PersistenceStartup;
import tools.descartes.teastore.recommender.servlet.TrainingSynchronizer;
import tools.descartes.teastore.registryclient.RegistryClient;
import tools.descartes.teastore.registryclient.Service;

/**
 * Starts the modules in the order the services came up: the UI is served immediately,
 * persistence fills the database, then images and recommender are prepared.
 */
@WebListener
public class AppStartup implements ServletContextListener {

  @Override
  public void contextInitialized(ServletContextEvent event) {
    RegistryClient.getClient().register(Service.WEBUI);
    RegistryClient.getClient().register(Service.AUTH);
    ClassLoader loader = Thread.currentThread().getContextClassLoader();
    start(loader, "persistence-startup", () -> {
      PersistenceStartup.initialize();
      RegistryClient.getClient().register(Service.PERSISTENCE);
      start(loader, "image-startup", () -> {
        SetupController.SETUP.startup();
        RegistryClient.getClient().register(Service.IMAGE);
      });
      start(loader, "recommender-startup", () -> {
        TrainingSynchronizer.getInstance().retrieveDataAndRetrain();
        RegistryClient.getClient().register(Service.RECOMMENDER);
      });
    });
  }

  @Override
  public void contextDestroyed(ServletContextEvent event) {
    SetupController.SETUP.teardown();
  }

  private static void start(ClassLoader loader, String name, Runnable task) {
    // the naming context (java:comp/env) is bound to the web application class loader
    Thread thread = new Thread(task, name);
    thread.setContextClassLoader(loader);
    thread.setDaemon(true);
    thread.start();
  }
}
