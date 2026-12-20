/**
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
package tools.descartes.teastore.persistence.repository;



import tools.descartes.teastore.persistence.domain.CategoryRepository;

/**
 * Class for managing the EclipseLink cache. There is a single instance, so no remote
 * caches have to be invalidated.
 * @author Joakim von Kistowski
 */
public final class CacheManager {

	/**
	 * Cache Manager singleton.
	 */
	public static final CacheManager MANAGER = new CacheManager();

	private CacheManager() {

	}

	/**
	 * Clears all caches.
	 */
	public void clearAllCaches() {
		CategoryRepository.REPOSITORY.getEMF().getCache().evictAll();
	}

	/**
	 * Evicts all cached instances of a class.
	 * @param entityClass the class
	 */
	public void clearCache(Class<?> entityClass) {
		CategoryRepository.REPOSITORY.getEMF().getCache().evict(entityClass);
	}

	/**
	 * There are no remote instances; kept for the entity listeners.
	 * @param entityClass the class
	 */
	public void clearRemoteCache(Class<?> entityClass) {
	}

	/**
	 * Clears the local cache.
	 */
	public void clearLocalCacheOnly() {
		CategoryRepository.REPOSITORY.getEMF().getCache().evictAll();
	}

	/**
	 * Closes the local entity manager factory.
	 */
	public void resetLocalEMF() {
		EMFManager.clearEMF();
	}
}
