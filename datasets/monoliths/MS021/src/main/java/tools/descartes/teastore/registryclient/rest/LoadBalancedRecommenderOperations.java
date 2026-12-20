package tools.descartes.teastore.registryclient.rest;

import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import tools.descartes.teastore.entities.OrderItem;
import tools.descartes.teastore.recommender.algorithm.RecommenderSelector;
import tools.descartes.teastore.recommender.servlet.TrainingSynchronizer;
import tools.descartes.teastore.registryclient.RegistryClient;
import tools.descartes.teastore.registryclient.Service;

/**
 * In-process calls into the recommender module; empty results if it is not ready or fails.
 */
public final class LoadBalancedRecommenderOperations {

  private static final Logger LOG =
      LoggerFactory.getLogger(LoadBalancedRecommenderOperations.class);

  private LoadBalancedRecommenderOperations() {
  }

  private static boolean available() {
    return RegistryClient.getClient().isAvailable(Service.RECOMMENDER);
  }

  public static List<Long> getRecommendations(List<OrderItem> order, Long uid) {
    if (!available()) {
      return new ArrayList<>();
    }
    try {
      List<OrderItem> items = order.stream().map(OrderItem::new).collect(Collectors.toList());
      return new ArrayList<>(RecommenderSelector.getInstance().recommendProducts(uid, items));
    } catch (RuntimeException e) {
      LOG.error("Recommendation failed", e);
      return new ArrayList<>();
    }
  }

  /**
   * Whether training has finished.
   * @return false if the module is not ready
   */
  public static boolean isReady() {
    return available() && TrainingSynchronizer.getInstance().isReady();
  }
}
